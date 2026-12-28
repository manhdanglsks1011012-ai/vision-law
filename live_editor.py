"""Visual Markdown editor with editable tables.

The document is a view. Rendering typed Markdown never triggers autosave
or enters the source undo history on its own.
"""
import re,json,time,math
from contextlib import contextmanager
from functools import wraps
from PyQt6.QtCore import Qt,QTimer,QPoint,QUrl,QEvent,pyqtSignal
from PyQt6.QtGui import (QTextCursor,QTextCharFormat,QTextBlockFormat,QFont,QColor,
 QTextDocumentFragment,QTextFormat,QTextListFormat,QTextTableFormat,QTextLength,QAction,QKeySequence)
from PyQt6.QtWidgets import (QTextEdit,QMenu,QInputDialog,QApplication,QTableWidget,QTableWidgetItem,QTableWidgetSelectionRange,
 QWidgetAction,QToolButton,QWidget,QHBoxLayout,QComboBox,QDialog,QFormLayout,QLineEdit,QDialogButtonBox,QMessageBox)
from reading_view import literal_list_markers,document_tables,table_column_weights,normalize_tables
from markdown_links import RAW,LINK,ACCENT,apply_accents,normalize_pasted_links,normalized_url
from footnotes import REF,MARKER,DEFINITION,CONTINUATION,REFERENCE,DEFINE,reference_format,normalize_legacy_footnotes,fragment as markdown_fragment
WIDTHS=re.compile(r'\n?<!-- vision-law-table-widths: (.*?) -->\n?')

def hide_wikilinks(text):
    hidden=[];lines=[];fence=None
    pattern=re.compile(r'!?\[\[[^\]]+\]\]')
    for line in text.split('\n'):
        match=re.match(r'^\s*(```+|~~~+)',line)
        if match:
            token=match[1][0];fence=None if fence==token else token;lines.append(line);continue
        if fence:lines.append(line);continue
        pieces=re.split(r'(`+[^`]*`+)',line)
        for i,piece in enumerate(pieces):
            if piece.startswith('`'):continue
            def keep(match):hidden.append(match[0]);return ''
            pieces[i]=pattern.sub(keep,piece)
        lines.append(''.join(pieces))
    return '\n'.join(lines),hidden

def _escape(text):
    return re.sub(r'([\\*_`\[\]|])',r'\\\1',text)

def inline_source(block):
    if block.blockFormat().property(RAW):return block.text()
    out=[];it=block.begin()
    while not it.atEnd():
        fragment=it.fragment();it+=1
        if not fragment.isValid():continue
        value=fragment.text().replace('\u2028','\n');fmt=fragment.charFormat()
        if fmt.property(REF):
            label=str(fmt.property(REF));reference='[^'+label+']'
            if value==label:out.append(reference)
            elif value.endswith(label):out.append(_escape(value[:-len(label)])+reference)
            elif value.startswith(label):out.append(reference+_escape(value[len(label):]))
            else:out.append(_escape(value))
            continue
        if fmt.property(MARKER):
            label=str(fmt.property(MARKER));value=value.replace(label+' ↩','',1) if label+' ↩' in value else value.replace('↳','',1)
            out.append(_escape(value));continue
        if fmt.fontFixedPitch():value='`'+value.replace('`','\\`')+'`'
        else:
            value=_escape(value)
            if fmt.fontWeight()>=QFont.Weight.Bold:
                match=re.match(r'^(\s*)(.*?)(\s*)$',value,re.S)
                value=match[1]+('**'+match[2]+'**' if match[2] else '')+match[3]
            if fmt.fontItalic():value='*'+value+'*'
            if fmt.fontUnderline() and not fmt.isAnchor():value='<u>'+value+'</u>'
            if fmt.fontStrikeOut():value='~~'+value+'~~'
            if fmt.background().style()!=Qt.BrushStyle.NoBrush and fmt.background().color().alpha()>0:
                value=re.sub(r'\S(?:[^\n]*\S)?',lambda match:'=='+match[0]+'==',value)
        if fmt.isAnchor() and fmt.anchorHref():value='['+value+']('+fmt.anchorHref()+')'
        if fmt.isImageFormat():
            from note_images import image_source
            value=image_source(fmt.toImageFormat())
        out.append(value)
    return ''.join(out)

def has_source_markup(block):
    """Escaping literal punctuation for storage is not editable formatting."""
    fmt=block.blockFormat()
    if fmt.headingLevel() or fmt.property(DEFINITION) or fmt.property(CONTINUATION):return True
    it=block.begin()
    while not it.atEnd():
        fragment=it.fragment();it+=1
        if not fragment.isValid():continue
        char=fragment.charFormat()
        if (char.isAnchor() or char.fontFixedPitch() or char.fontWeight()>=QFont.Weight.Bold
                or char.fontItalic() or char.fontUnderline() or char.fontStrikeOut()
                or char.property(REF) or char.property(MARKER)
                or (char.background().style()!=Qt.BrushStyle.NoBrush and char.background().color().alpha()>0)):
            return True
    return False

def edit_action(method):
    @wraps(method)
    def action(self,*args,**kwargs):
        with self.history_action(method.__name__):return method(self,*args,**kwargs)
    return action

class LiveEditor(QTextEdit):
    linkActivated=pyqtSignal(QUrl)
    highlightModeChanged=pyqtSignal(bool)
    def __init__(self,text='',parent=None,vault_root=None,note_path=None):
        super().__init__(parent);self.setAcceptRichText(True);self.setUndoRedoEnabled(False)
        self._loading=False;self._original='';self._dirty=False;self._states=[];self._state_index=0;self._history_time=0
        self._resize=None;self._raw_number=None;self._hidden=[];self._source_cache=None
        self._action_depth=0;self._history_kind=None;self._views=[]
        self.highlight_mode=False
        self.setMouseTracking(True);self.setTabStopDistance(28)
        self.setPlaceholderText('Viết nội dung ở đây…')
        from note_images import set_context
        set_context(self,vault_root,note_path)
        from inline_comments import InlineComments
        self.inline_comments=InlineComments(self)
        self.setPlainText(text)
        self.textChanged.connect(self._edited)
        self.cursorPositionChanged.connect(self._queue_reveal)
        self._accent_timer=QTimer(self);self._accent_timer.setSingleShot(True);self._accent_timer.timeout.connect(lambda:apply_accents(self))
        self._reveal_timer=QTimer(self);self._reveal_timer.setSingleShot(True);self._reveal_timer.timeout.connect(self.refresh_cursor_blocks)
        from note_images import ImageTools
        self.images=ImageTools(self)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,'inline_comments'):
            self.inline_comments.resize_popup()

    def scrollContentsBy(self, dx, dy):
        super().scrollContentsBy(dx, dy)
        # Scrolling to keep the caret visible can happen while typing.
        # Refresh the editor surface after Qt shifts the existing pixels.
        self.viewport().update()

    def setPlainText(self,text):
        if hasattr(self,'images'):
            self.images.grip.finish();self.images.hide()
        from inline_comments import split_comments,comment_suffix
        raw,comments=split_comments(str(text))
        text=normalize_legacy_footnotes(normalize_pasted_links(raw))
        blocked=self.blockSignals(True);self._loading=True
        self._original=text+comment_suffix(comments)
        self._dirty=False;self._raw_number=None;self._source_cache=None
        widths=WIDTHS.search(text)
        visible=WIDTHS.sub('',text)
        from table_merging import extract_spans
        visible,spans=extract_spans(visible)
        visible,self._hidden=hide_wikilinks(visible)
        if spans:visible+='\n<!-- vision-law-table-spans: '+json.dumps(spans,separators=(',',':'))+' -->'
        from reading_view import render_markdown
        render_markdown(self,visible)
        self.setUndoRedoEnabled(False)
        for table in self.tables():self.set_table_widths(table,[1]*table.columns())
        if widths:
            try:
                for table,values in zip(self.tables(),json.loads(widths[1])):
                    if isinstance(values,dict):
                        self.set_table_widths(table,values['columns']);f=table.format();f.setWidth(QTextLength(QTextLength.Type.PercentageLength,float(values.get('width',100))));table.setFormat(f)
                    else:self.set_table_widths(table,values)
            except (ValueError,TypeError):pass
        self.inline_comments.restore(comments)
        apply_accents(self)
        self.document().setModified(False);self._loading=False;self.blockSignals(blocked)
        self.setCurrentCharFormat(QTextCharFormat())
        self._states=[self._original];self._state_index=0;self._history_time=0;self._history_kind=None
        self._views=[self._capture_view()]
        if not blocked:
            self._loading=True;self.textChanged.emit();self._loading=False

    def tables(self):
        return document_tables(self.document())

    def _serialize(self):
        lines=[];block=self.document().firstBlock();visited=set();list_numbers={}
        widths=[];spans=[];last_was_table=False
        while block.isValid():
            cursor=QTextCursor(block);table=cursor.currentTable()
            if table:
                if table.firstPosition() in visited:block=block.next();continue
                visited.add(table.firstPosition());rows=[];table_spans=[]
                for row in range(table.rows()):
                    values=[]
                    for col in range(table.columns()):
                        cell=table.cellAt(row,col)
                        if cell.row()!=row or cell.column()!=col:values.append('');continue
                        b=cell.firstCursorPosition().block();parts=[]
                        end=cell.lastCursorPosition().position()
                        while b.isValid() and b.position()<=end:
                            parts.append(inline_source(b))
                            b=b.next()
                        if cell.rowSpan()>1 or cell.columnSpan()>1:table_spans.append({'row':row,'column':col,'rows':cell.rowSpan(),'columns':cell.columnSpan(),'content':'\n\n'.join(parts)})
                        values.append('<br>'.join(parts).replace('\n','<br>'))
                    rows.append('| '+' | '.join(values)+' |')
                if rows:
                    if lines:lines.append('')
                    lines.append(rows[0]);lines.append('| '+' | '.join(['---']*table.columns())+' |');lines.extend(rows[1:])
                    last_was_table=True
                spans.append({'cells':table_spans})
                weights=table_column_weights(table);total=sum(weights)
                widths.append({'columns':[round(v/total*100,3) for v in weights],'width':table.format().width().rawValue() or 100})
                block=self.document().findBlock(table.lastPosition()).next();continue
            from table_spacing import TABLE_SPACER,ordinary_empty
            if block.blockFormat().property(TABLE_SPACER) and ordinary_empty(block):block=block.next();continue
            if last_was_table:lines.append('');last_was_table=False
            text=inline_source(block);fmt=block.blockFormat();level=fmt.headingLevel();listing=block.textList()
            if not fmt.property(RAW) and (fmt.property(DEFINITION) or fmt.property(CONTINUATION)):
                if fmt.property(DEFINITION):text='[^'+str(fmt.property(DEFINITION))+']: '+text.lstrip(' ').replace('\n','\n    ')
                else:text='    '+text.lstrip(' ').replace('\n','\n    ')
                lines.append(text);block=block.next();continue
            if fmt.hasProperty(QTextFormat.Property.BlockTrailingHorizontalRulerWidth):
                lines.append('---');block=block.next();continue
            if not fmt.property(RAW):
                if level:text='#'*level+' '+text
                elif listing:
                    lf=listing.format();indent=max(0,lf.indent()-1)
                    if lf.style() in (QTextListFormat.Style.ListDecimal,QTextListFormat.Style.ListLowerAlpha,QTextListFormat.Style.ListUpperAlpha):
                        number=listing.itemNumber(block)+lf.start();bullet=str(number)+'. '
                    else:bullet='- '
                    marker=fmt.marker()
                    if marker==QTextBlockFormat.MarkerType.Checked:bullet+='[x] '
                    elif marker==QTextBlockFormat.MarkerType.Unchecked:bullet+='[ ] '
                    text='    '*indent+bullet+text
                elif fmt.property(QTextFormat.Property.BlockCodeLanguage) is not None:
                    # Qt code blocks are individual lines; fence handled below.
                    pass
                else:
                    text=re.sub(r'^(\s*)(> )',r'\1\\\2',text)
                    text=re.sub(r'^(\s*[-+*] )\\\[([ xX])\\\]',r'\1[\2]',text)
                    text='    '*fmt.indent()+text
                quote=fmt.property(QTextFormat.Property.BlockQuoteLevel) or 0
                if quote:text='> '*int(quote)+text
            # Retain code fences and literal code exactly as a block sequence.
            language=fmt.property(QTextFormat.Property.BlockCodeLanguage)
            if language is not None and not fmt.property(RAW):
                code=[]
                while block.isValid() and block.blockFormat().property(QTextFormat.Property.BlockCodeLanguage) is not None:
                    code.append(block.text());block=block.next()
                lines.extend(['```'+str(language)]+code+['```']);continue
            lines.append(text);block=block.next()
        result='\n'.join(lines)
        if self._hidden:result+='\n'+''.join(self._hidden)
        if widths:result+='\n<!-- vision-law-table-widths: '+json.dumps(widths,separators=(',',':'))+' -->'
        if any(entry['cells'] for entry in spans):result+='\n<!-- vision-law-table-spans: '+json.dumps(spans,separators=(',',':'))+' -->'
        return result+self.inline_comments.suffix()

    def toPlainText(self):
        if not self._dirty:return self._original
        if self._source_cache is None:self._source_cache=self._serialize()
        return self._source_cache

    def visibleText(self):return QTextEdit.toPlainText(self)

    def _edited(self):
        if self._loading:return
        self._dirty=True;self._source_cache=None
        cursor=self.textCursor();block=cursor.block();fmt=block.blockFormat()
        if (cursor.currentTable() or block.textList() or re.match(r'^\s*(?:\d+[.)]|[-+*]) ',block.text())) and (LINK.search(block.text()) or REFERENCE.search(block.text())) and not fmt.property(RAW):
            blocked=self.blockSignals(True);self._loading=True
            try:self._render_structured_links(block)
            finally:self.blockSignals(blocked);self._loading=False
        syntax=REFERENCE.search(block.text()) or LINK.search(block.text()) or re.search(r'(\*\*.+?\*\*|==.+?==|~~.+?~~|<u>|^#{1,6} |\\[.\*\[\]])',block.text()) or re.fullmatch(r' {0,3}[_*-]+ *',block.text())
        if syntax and (not cursor.currentTable() or LINK.search(block.text())) and not block.textList() and fmt.property(QTextFormat.Property.BlockCodeLanguage) is None:
            blocked=self.blockSignals(True);self._loading=True
            fmt.setProperty(RAW,True);cursor.setBlockFormat(fmt);self._raw_number=block.blockNumber()
            self._loading=False;self.blockSignals(blocked)
        if hasattr(self,'_accent_timer'):self._accent_timer.start(100)
        from reading_view import apply_spacing
        apply_spacing(self,block)
        if not self._action_depth:self._record_history('external',False)

    def _capture_view(self):
        cursor=self.textCursor()
        return dict(fragment=QTextDocumentFragment(self.document()),position=cursor.position(),anchor=cursor.anchor(),
                    raw=self._raw_number,hidden=list(self._hidden),scroll=self.verticalScrollBar().value())

    @contextmanager
    def history_action(self,kind,group=False):
        outer=not self._action_depth
        if outer:
            cursor=self.textCursor();position=(cursor.position(),cursor.anchor())
            previous=self._views[self._state_index] if self._state_index<len(self._views) else None
            contiguous=previous is not None and position==(previous['position'],previous['anchor'])
            merge=group and contiguous and self._history_kind==kind and time.monotonic()-self._history_time<.75 and self._state_index==len(self._states)-1
            while len(self._views)<len(self._states):self._views.append(None)
            self._views[self._state_index]=self._capture_view()
        self._action_depth+=1
        try:yield
        finally:
            self._action_depth-=1
            if outer:self._record_history(kind,merge)

    def _record_history(self,kind,merge):
        value=self.toPlainText()
        if self._states and value==self._states[self._state_index]:
            if kind=='command':self._history_kind=None;self._history_time=0
            return
        snapshot=self._capture_view()
        if merge and self._state_index>0:
            self._states=self._states[:self._state_index+1];self._states[-1]=value
            self._views=self._views[:self._state_index+1];self._views[-1]=snapshot
        else:
            self._states=self._states[:self._state_index+1]+[value]
            self._views=self._views[:self._state_index+1]+[snapshot];self._state_index+=1
            if len(self._states)>150:self._states.pop(0);self._views.pop(0);self._state_index-=1
        self._history_time=time.monotonic();self._history_kind=kind

    def _history_step(self,step):
        index=self._state_index+step
        if not 0<=index<len(self._states):return
        self._reveal_timer.stop();self._accent_timer.stop()
        text=self._states[index];view=self._views[index] if index<len(self._views) else None
        blocked=self.blockSignals(True);self._loading=True
        try:
            if view is None:
                states=list(self._states);views=list(self._views);self.setPlainText(text)
                self._states=states;self._views=views
            else:
                self.document().clear();QTextCursor(self.document()).insertFragment(view['fragment'])
                normalize_tables(self.document())
                self._original=text;self._dirty=False;self._source_cache=None
                self._raw_number=view['raw'];self._hidden=list(view['hidden'])
                cursor=QTextCursor(self.document());limit=self.document().characterCount()-1
                cursor.setPosition(min(view['anchor'],limit));cursor.setPosition(min(view['position'],limit),QTextCursor.MoveMode.KeepAnchor)
                self.setTextCursor(cursor);self.verticalScrollBar().setValue(view['scroll'])
                from inline_comments import split_comments
                self.inline_comments.restore(split_comments(text)[1])
                apply_accents(self)
            self._state_index=index;self._history_time=0;self._history_kind=None
            self.document().setModified(True)
        finally:self._loading=False;self.blockSignals(blocked)
        # Consumers see only the completed restored operation; never an intermediate render.
        self._loading=True
        try:self.textChanged.emit()
        finally:self._loading=False
    def undo(self):self._history_step(-1)
    def redo(self):self._history_step(1)

    def _queue_reveal(self):
        if not self._loading and not self._action_depth:self._history_kind=None;self._history_time=0
        if not self._loading and not self.textCursor().hasSelection():
            fmt=self.currentCharFormat()
            if fmt.property(REF) or fmt.property(MARKER):self.setCurrentCharFormat(QTextCharFormat())
        if hasattr(self,'_reveal_timer') and not self._loading:self._reveal_timer.start(25)

    def refresh_cursor_blocks(self):
        if self._loading or getattr(self,'_link_dialog_open',False):return
        cursor=self.textCursor()
        if cursor.hasSelection():return
        number=cursor.blockNumber();offset=cursor.positionInBlock()
        if number==self._raw_number and self.hasFocus():return
        old=self._raw_number
        if old is None:return
        from inline_comments import split_comments
        comments=split_comments(self.inline_comments.suffix())[1]
        self._raw_number=None
        self._loading=True;blocked=self.blockSignals(True);was_modified=self.document().isModified()
        try:
            if old is not None:
                block=self.document().findBlockByNumber(old)
                if block.isValid() and block.blockFormat().property(RAW):
                    raw=block.text();c=QTextCursor(block);c.movePosition(QTextCursor.MoveOperation.StartOfBlock);c.movePosition(QTextCursor.MoveOperation.EndOfBlock,QTextCursor.MoveMode.KeepAnchor)
                    if re.fullmatch(r' {0,3}(?:(?:_ *){3,}|(?:- *){3,}|(?:\* *){3,})',raw):
                        # Qt's Markdown HR fragment includes a leading paragraph.
                        # Navigation must render this existing block in place.
                        c.removeSelectedText();fmt=QTextBlockFormat()
                        fmt.setProperty(QTextFormat.Property.BlockTrailingHorizontalRulerWidth,QTextLength(QTextLength.Type.PercentageLength,100))
                        c.setBlockFormat(fmt)
                    else:
                        c.insertFragment(markdown_fragment(literal_list_markers(raw)));__import__('footnotes').decorate(self.document())
                    fmt=c.blockFormat();fmt.clearProperty(RAW)
                    marker=re.match(r'^ {0,3}(#{1,6})[ \t]+',raw);fmt.setHeadingLevel(len(marker[1]) if marker else 0);c.setBlockFormat(fmt)
            target=cursor.block()
            if not target.isValid():return
            c=QTextCursor(target);fmt=c.blockFormat()
            if fmt.property(RAW):self._raw_number=number
            target=target if target.isValid() else cursor.block()
            c=QTextCursor(target)
            c.setPosition(min(target.position()+offset,target.position()+target.length()-1));self.setTextCursor(c)
        finally:
            from reading_view import apply_spacing
            if old is not None:
                previous=self.document().findBlockByNumber(old)
                if previous.isValid():apply_spacing(self,previous)
            apply_spacing(self,self.textCursor().block())
            if comments:self.inline_comments.restore(comments,reset_ui=False)
            apply_accents(self)
            self.document().setModified(was_modified);self.blockSignals(blocked);self._loading=False

    def focusInEvent(self,event):super().focusInEvent(event);self._queue_reveal()
    def focusOutEvent(self,event):
        super().focusOutEvent(event)
        # Leaving for toolbar must preserve a selected range.
        if not self.textCursor().hasSelection():self._reveal_timer.start(25)

    def selection_has_highlight(self):
        cursor=self.textCursor()
        start,end=cursor.selectionStart(),cursor.selectionEnd()
        if start==end:return False
        block=self.document().findBlock(start)
        while block.isValid() and block.position()<end:
            fragments=block.begin()
            while not fragments.atEnd():
                fragment=fragments.fragment()
                fragments+=1
                if fragment.position()>=end:break
                if fragment.position()+fragment.length()<=start:continue
                background=fragment.charFormat().background()
                if background.style()!=Qt.BrushStyle.NoBrush and background.color().alpha()>0:
                    return True
            block=block.next()
        return False

    @edit_action
    def _format(self,kind):
        self._history_time=0;cursor=self.textCursor()
        if cursor.blockFormat().property(RAW):
            mapping={'bold':'**','italic':'*','underline':'<u>','strike':'~~','highlight':'==','code':'`'}
            marker=mapping[kind];closing='</u>' if marker=='<u>' else marker
            selected=cursor.selectedText().replace('\u2029','\n')
            if selected.startswith(marker) and selected.endswith(closing) and len(selected)>=len(marker)+len(closing):cursor.insertText(selected[len(marker):-len(closing)])
            else:cursor.insertText(marker+selected+closing)
            self.setTextCursor(cursor);return
        fmt=QTextCharFormat();current=cursor.charFormat()
        if kind=='bold':fmt.setFontWeight(QFont.Weight.Normal if current.fontWeight()>=QFont.Weight.Bold else QFont.Weight.Bold)
        elif kind=='italic':fmt.setFontItalic(not current.fontItalic())
        elif kind=='underline':fmt.setFontUnderline(not current.fontUnderline())
        elif kind=='strike':fmt.setFontStrikeOut(not current.fontStrikeOut())
        elif kind=='highlight':
            highlighted=self.selection_has_highlight() if cursor.hasSelection() else (
                current.background().style()!=Qt.BrushStyle.NoBrush and current.background().color().alpha()>0)
            fmt.setBackground(Qt.GlobalColor.transparent if highlighted else QColor('#665522'))
        elif kind=='code':fmt.setFontFixedPitch(not current.fontFixedPitch())
        cursor.mergeCharFormat(fmt);self.mergeCurrentCharFormat(fmt)
    def wrap(self,marker):
        self._format({'**':'bold','*':'italic','<u>':'underline','~~':'strike','==':'highlight','`':'code'}[marker])

    def set_highlight_mode(self,enabled):
        self.highlight_mode=bool(enabled)
        self.highlightModeChanged.emit(self.highlight_mode)
        if self.highlight_mode:self.paint_highlight()

    @edit_action
    def paint_highlight(self):
        if self.isReadOnly() or not self.textCursor().hasSelection():return
        cursor=self.textCursor()
        if cursor.blockFormat().property(RAW):
            selected=cursor.selectedText().replace('\u2029','\n')
            if not (selected.startswith('==') and selected.endswith('==')):
                start=cursor.selectionStart();cursor.insertText('=='+selected+'==')
                end=cursor.position();cursor.setPosition(start);cursor.setPosition(end,QTextCursor.MoveMode.KeepAnchor)
                self.setTextCursor(cursor)
        else:
            fmt=QTextCharFormat();fmt.setBackground(QColor('#665522'));cursor.mergeCharFormat(fmt)
    @edit_action
    def heading(self,level):
        self._history_time=0;c=self.textCursor();fmt=c.blockFormat()
        if fmt.property(RAW):
            # Replace only the marker on this paragraph, never its paragraph separator.
            block=c.block();start=block.position();position=c.position();anchor=c.anchor()
            source=block.text();match=re.match(r'^ {0,3}#{1,6}[ \t]+',source)
            old_prefix=match.end() if match else 0;prefix='#'*level+' ' if level else ''
            replacement=prefix+source[old_prefix:];delta=len(prefix)-old_prefix
            def remap(value):
                if value<start:return value
                if value<=start+old_prefix:return start+min(value-start,len(prefix))
                return value+delta
            blocked=self.blockSignals(True);self._loading=True
            try:
                c.movePosition(QTextCursor.MoveOperation.StartOfBlock);c.movePosition(QTextCursor.MoveOperation.EndOfBlock,QTextCursor.MoveMode.KeepAnchor)
                c.insertText(replacement,QTextCharFormat())
                fmt=QTextBlockFormat();fmt.setProperty(RAW,True);c.setBlockFormat(fmt)
                self._raw_number=c.blockNumber()
                cursor=QTextCursor(self.document());cursor.setPosition(remap(anchor));cursor.setPosition(remap(position),QTextCursor.MoveMode.KeepAnchor);self.setTextCursor(cursor)
            finally:self.blockSignals(blocked);self._loading=False
            self._edited();self.textChanged.emit();return
        fmt.setHeadingLevel(level);c.setBlockFormat(fmt)
        char=QTextCharFormat();char.setFontWeight(QFont.Weight.Bold if level else QFont.Weight.Normal);char.setFontPointSize(__import__('heading_folding').base_size(self));c.mergeBlockCharFormat(char)
    @edit_action
    def indent(self,outdent=False):
        self._history_time=0
        c=self.textCursor()
        if c.blockFormat().property(RAW):
            c.select(QTextCursor.SelectionType.BlockUnderCursor);text=c.selectedText()
            c.insertText(re.sub(r'^( {1,4}|\t)','',text) if outdent else '    '+text);return
        listing=c.currentList()
        if listing:
            f=listing.format();f.setIndent(max(1,f.indent()+(-1 if outdent else 1)));listing.setFormat(f)
        else:
            f=c.blockFormat();f.setIndent(max(0,f.indent()+(-1 if outdent else 1)));c.mergeBlockFormat(f)
    @edit_action
    def make_list(self,ordered=False,task=False):
        self._history_time=0;c=self.textCursor()
        if c.blockFormat().property(RAW):
            c.select(QTextCursor.SelectionType.BlockUnderCursor);c.insertText(('1. ' if ordered else '- ')+('[ ] ' if task else '')+c.selectedText());return
        c.movePosition(QTextCursor.MoveOperation.StartOfBlock);c.insertText(('1. ' if ordered else '- ')+('[ ] ' if task else ''));self.setTextCursor(c)
    @edit_action
    def quote(self):
        c=self.textCursor()
        if c.blockFormat().property(RAW):
            c.select(QTextCursor.SelectionType.BlockUnderCursor);c.insertText('> '+c.selectedText());return
        f=c.blockFormat();f.setProperty(QTextFormat.Property.BlockQuoteLevel,1);c.setBlockFormat(f)

    def set_table_widths(self,table,values):
        if len(values)!=table.columns() or any(not isinstance(x,(float,int)) or (not math.isfinite(x) or not 0<x<=10000) for x in values):return
        total=sum(values);f=table.format()
        if not f.width().rawValue():f.setWidth(QTextLength(QTextLength.Type.PercentageLength,100))
        f.setColumnWidthConstraints([QTextLength(QTextLength.Type.PercentageLength,x/total*100) for x in values]);table.setFormat(f)
    def mark_table_insertion_line(self, block):
        """The empty paragraph used to insert a table is its boundary, not a gap."""
        from table_spacing import TABLE_SPACER, ordinary_empty
        from reading_view import apply_spacing
        if not block.isValid() or not ordinary_empty(block):
            return
        following = block.next()
        if not following.isValid() or not QTextCursor(following).currentTable():
            return
        fmt = block.blockFormat()
        fmt.setProperty(TABLE_SPACER, True)
        QTextCursor(block).setBlockFormat(fmt)
        apply_spacing(self, block)

    @edit_action
    def insert_table(self,rows=3,columns=3):
        self._history_time=0;c=self.textCursor();fmt=QTextTableFormat();fmt.setHeaderRowCount(1);fmt.setBorder(1);fmt.setCellPadding(7);fmt.setCellSpacing(0);fmt.setBorderBrush(QColor('#736d7c'))
        insertion_line = c.block()
        table=c.insertTable(rows,columns,fmt)
        self.mark_table_insertion_line(insertion_line)
        self.set_table_widths(table,[100/columns]*columns);self.setTextCursor(table.cellAt(0,0).firstCursorPosition());self.setFocus();return table
    @edit_action
    def table_operation(self,op):
        if self.isReadOnly() and op not in ('select-row','select-column','select-table'):return
        c=self.textCursor();table=c.currentTable()
        if table is None:return
        self._whole_table_selection=None
        cell=table.cellAt(c);self._history_time=0
        first_row,row_count,first_column,column_count=c.selectedTableCells() if c.hasComplexSelection() else (cell.row(),1,cell.column(),1)
        if op=='row-add':table.insertRows(cell.row()+1,1)
        elif op=='column-add':table.insertColumns(cell.column()+1,1);self.set_table_widths(table,[1]*table.columns())
        elif op=='row-delete':table.removeRows(first_row,row_count)
        elif op=='column-delete':table.removeColumns(first_column,column_count)
        elif op=='equal':self.set_table_widths(table,[1]*table.columns())
        elif op=='merge':
            from table_merging import selected_rectangle
            rectangle=selected_rectangle(c)
            if rectangle:
                table.mergeCells(*rectangle);self.setTextCursor(table.cellAt(rectangle[0],rectangle[1]).firstCursorPosition())
        elif op=='split':
            anchors={(table.cellAt(r,k).row(),table.cellAt(r,k).column()) for r in range(first_row,first_row+row_count) for k in range(first_column,first_column+column_count)}
            for r,k in sorted(anchors):table.splitCell(r,k,1,1)
        elif op=='table-width':
            value,ok=QInputDialog.getDouble(self,'Độ rộng bảng','Tỷ lệ vùng viết (%)',table.format().width().rawValue() or 100,10,100,1)
            if ok:
                f=table.format();f.setWidth(QTextLength(QTextLength.Type.PercentageLength,value));table.setFormat(f)
        elif op=='column-width':
            value,ok=QInputDialog.getDouble(self,'Độ rộng cột','Tỷ lệ (%)',100/table.columns(),2,95,1)
            if ok:
                cols=table.columns();remaining=max(1,100-value);values=[remaining/max(1,cols-1)]*cols;values[cell.column()]=value;self.set_table_widths(table,values)
        elif op=='select-row':
            c=table.cellAt(cell.row(),0).firstCursorPosition();c.setPosition(table.cellAt(cell.row(),table.columns()-1).lastCursorPosition().position(),QTextCursor.MoveMode.KeepAnchor);self.setTextCursor(c)
        elif op=='select-column':
            c=table.cellAt(0,cell.column()).firstCursorPosition();c.setPosition(table.cellAt(table.rows()-1,cell.column()).lastCursorPosition().position(),QTextCursor.MoveMode.KeepAnchor);self.setTextCursor(c)
        elif op=='select-table':
            c.setPosition(table.firstPosition());c.setPosition(table.lastPosition(),QTextCursor.MoveMode.KeepAnchor);self.setTextCursor(c)
            self._whole_table_selection=(table,c.anchor(),c.position())
        elif op=='delete':
            c.setPosition(table.firstPosition()-1);c.setPosition(table.lastPosition()+1,QTextCursor.MoveMode.KeepAnchor);c.removeSelectedText();self.setTextCursor(c)
        self.setFocus(Qt.FocusReason.OtherFocusReason)

    @edit_action
    def delete_selection(self):
        if self.isReadOnly():return
        if not self.delete_selected_table() and self.textCursor().hasSelection():
            cursor=self.textCursor();cursor.removeSelectedText();self.setTextCursor(cursor)
        self.setFocus(Qt.FocusReason.OtherFocusReason)

    @edit_action
    def clear_selected_contents(self):
        if self.isReadOnly() or not self.textCursor().hasSelection():return
        cursor=self.textCursor();cursor.removeSelectedText();self.setTextCursor(cursor);self.setFocus(Qt.FocusReason.OtherFocusReason)

    def delete_selected_table(self):
        cursor=self.textCursor();table=cursor.currentTable()
        if self.isReadOnly() or table is None:return False
        marker=getattr(self,'_whole_table_selection',None)
        explicit=marker is not None and marker[0] is table and marker[1:]==(cursor.anchor(),cursor.position())
        full_cells=cursor.hasComplexSelection() and cursor.selectedTableCells()==(0,table.rows(),0,table.columns())
        if explicit or full_cells:self.table_operation('delete');return True
        if not cursor.hasComplexSelection():return False
        row,rows,column,columns=cursor.selectedTableCells()
        if columns==table.columns():self.table_operation('row-delete');return True
        if rows==table.rows():self.table_operation('column-delete');return True
        choices=[f'Xóa {rows} hàng chứa vùng chọn (gồm cả các ô khác trong hàng)',f'Xóa {columns} cột chứa vùng chọn (gồm cả các ô khác trong cột)']
        choice,ok=QInputDialog.getItem(self,'Xóa phần bảng đã chọn','Vùng chọn chỉ chiếm một phần hàng/cột. Chọn cách xóa cấu trúc:',choices,0,False)
        if ok:self.table_operation('row-delete' if choice==choices[0] else 'column-delete')
        return True
    def table_menu(self):
        menu=QMenu(self)
        menu.setStyleSheet('QMenu { background:#262626; color:#dcddde; border:1px solid #454545; padding:5px; font-size:13px; } QMenu::item { padding:7px 18px; } QMenu::item:selected { background:#40364f; }')
        from table_picker import TableSizePicker
        grid=TableSizePicker(6,8);grid.horizontalHeader().hide();grid.verticalHeader().hide();grid.setMouseTracking(True);grid.setToolTip('Chọn số hàng × cột')
        grid.setStyleSheet('QTableWidget { background:#262626; color:#dcddde; gridline-color:#615969; border:1px solid #454545; padding:0; } QTableWidget::item { background:#302c37; padding:0; } QTableWidget::item:selected { background:#70558f; }')
        grid.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff);grid.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        for row in range(6):
            for col in range(8):
                item=QTableWidgetItem('');item.setFlags(Qt.ItemFlag.ItemIsEnabled|Qt.ItemFlag.ItemIsSelectable);grid.setItem(row,col,item)
        grid.horizontalHeader().setMinimumSectionSize(20);grid.verticalHeader().setMinimumSectionSize(20)
        for i in range(8):grid.setColumnWidth(i,26)
        for i in range(6):grid.setRowHeight(i,24)
        grid.setFixedSize(grid.horizontalHeader().length()+2*grid.frameWidth(),grid.verticalHeader().length()+2*grid.frameWidth())
        container=QWidget();container.setStyleSheet('background:#262626;border:none;')
        row=QHBoxLayout(container);row.setContentsMargins(8,6,8,6);row.addStretch();row.addWidget(grid);row.addStretch()
        action=QWidgetAction(menu);action.setDefaultWidget(container);menu.addAction(action)
        def highlight(r,c):
            grid.clearSelection();grid.setRangeSelected(QTableWidgetSelectionRange(0,0,r,c),True)
            grid.setToolTip(str(r+1)+' hàng × '+str(c+1)+' cột')
        grid.cellEntered.connect(highlight)
        grid.cellClicked.connect(lambda r,c:(self.insert_table(r+1,c+1),menu.close()))
        if self.textCursor().currentTable():
            menu.addSeparator()
            from table_merging import selected_rectangle
            merge=menu.addAction('Gộp ô đã chọn',lambda:self.table_operation('merge'))
            merge.setEnabled(not self.isReadOnly() and selected_rectangle(self.textCursor()) is not None)
            split=menu.addAction('Tách ô đã gộp',lambda:self.table_operation('split'))
            cursor=self.textCursor();table=cursor.currentTable();cell=table.cellAt(cursor)
            split.setEnabled(not self.isReadOnly() and (cursor.hasComplexSelection() or cell.rowSpan()>1 or cell.columnSpan()>1))
            menu.addSeparator()
            for label,op in [('Thêm hàng bên dưới','row-add'),('Thêm cột bên phải','column-add'),('Xóa hàng','row-delete'),('Xóa cột','column-delete'),('Chọn hàng','select-row'),('Chọn cột','select-column'),('Chọn bảng','select-table'),('Chia đều độ rộng cột','equal'),('Độ rộng bảng…','table-width'),('Độ rộng cột…','column-width'),('Xóa bảng','delete')]:menu.addAction(label,lambda checked=False,o=op:self.table_operation(o))
        return menu

    @edit_action
    def insert_footnote(self):
        c=QTextCursor(self.textCursor())
        if c.blockFormat().property(QTextFormat.Property.BlockCodeLanguage) is not None:return None
        labels=set(REFERENCE.findall(self.toPlainText()));number=max((int(label) for label in labels if label.isdecimal()),default=0)+1
        while str(number) in labels:number+=1
        label=str(number);self._history_time=0;blocked=self.blockSignals(True);self._loading=True
        try:
            c.setPosition(c.selectionEnd())
            if c.blockFormat().property(RAW):c.insertText('[^'+label+']',QTextCharFormat())
            else:c.insertText(label,reference_format(label))
            origin=c.block()
            if origin.blockFormat().property(RAW):
                raw=origin.text();render=QTextCursor(origin);render.movePosition(QTextCursor.MoveOperation.StartOfBlock);render.movePosition(QTextCursor.MoveOperation.EndOfBlock,QTextCursor.MoveMode.KeepAnchor);render.insertFragment(markdown_fragment(raw));__import__('footnotes').decorate(self.document())
                fmt=render.blockFormat();fmt.clearProperty(RAW)
                marker=re.match(r'^ {0,3}(#{1,6})[ \t]+',raw);fmt.setHeadingLevel(len(marker[1]) if marker else 0);render.setBlockFormat(fmt)
            end=QTextCursor(self.document());end.movePosition(QTextCursor.MoveOperation.End)
            if end.block().text():end.insertBlock(QTextBlockFormat(),QTextCharFormat())
            end.insertBlock(QTextBlockFormat(),QTextCharFormat());end.insertText('[^'+label+']: ',QTextCharFormat())
            fmt=QTextBlockFormat();fmt.setProperty(RAW,True);end.setBlockFormat(fmt)
            self.setTextCursor(end);self._raw_number=end.blockNumber();self.setCurrentCharFormat(QTextCharFormat())
        finally:self.blockSignals(blocked);self._loading=False
        self._edited();self.textChanged.emit();self.setFocus();self.ensureCursorVisible();return label

    def _render_structured_links(self,block):
        text=block.text()
        for match in reversed(list(LINK.finditer(text))):
            c=QTextCursor(block);start=block.position()+len(text[:match.start()].encode('utf-16-le'))//2
            c.setPosition(start);c.setPosition(start+len(match[0].encode('utf-16-le'))//2,QTextCursor.MoveMode.KeepAnchor)
            fmt=QTextCharFormat();fmt.setAnchor(True);fmt.setAnchorHref(match[2]);fmt.setForeground(QColor(ACCENT));fmt.setFontUnderline(True);c.insertText(match[1],fmt)
        text=block.text()
        for match in reversed(list(REFERENCE.finditer(text))):
            c=QTextCursor(block);start=block.position()+len(text[:match.start()].encode('utf-16-le'))//2
            c.setPosition(start);c.setPosition(start+len(match[0].encode('utf-16-le'))//2,QTextCursor.MoveMode.KeepAnchor);c.insertText(match[1],reference_format(match[1]))
        if self.textCursor().block()==block:self.setCurrentCharFormat(QTextCharFormat())

    @edit_action
    def insert_link(self,label,url,cursor=None):
        url=normalized_url(url);label=label.strip() or url;self._history_time=0
        c=QTextCursor(cursor or self.textCursor())
        if c.blockFormat().property(RAW):c.insertText('['+_escape(label)+']('+url+')',QTextCharFormat())
        else:
            fmt=QTextCharFormat();fmt.setAnchor(True);fmt.setAnchorHref(url);fmt.setFontUnderline(True);fmt.setForeground(QColor(ACCENT));c.insertText(label,fmt)
        self.setTextCursor(c);self.setCurrentCharFormat(QTextCharFormat());apply_accents(self)

    def insert_link_dialog(self):
        cursor=QTextCursor(self.textCursor());label=cursor.selectedText().replace('\u2029',' ');url=''
        if not label:
            block=cursor.block();offset=cursor.positionInBlock()
            if block.blockFormat().property(RAW):
                for match in LINK.finditer(block.text()):
                    if match.start()<=offset<=match.end():
                        label,url=match[1],match[2];cursor.setPosition(block.position()+match.start());cursor.setPosition(block.position()+match.end(),QTextCursor.MoveMode.KeepAnchor);break
            else:
                fmt=cursor.charFormat()
                if fmt.isAnchor():
                    url=fmt.anchorHref();it=block.begin();start=None;end=None
                    while not it.atEnd():
                        fragment=it.fragment();it+=1
                        if fragment.charFormat().anchorHref()==url:
                            start=fragment.position() if start is None else start;end=fragment.position()+fragment.length()
                    if start is not None:
                        cursor.setPosition(start);cursor.setPosition(end,QTextCursor.MoveMode.KeepAnchor);label=cursor.selectedText()
        dialog=QDialog(self);dialog.setWindowTitle('Chèn / sửa liên kết');dialog.resize(470,160);form=QFormLayout(dialog)
        title=QLineEdit(label);address=QLineEdit(url);address.setPlaceholderText('https://…');form.addRow('Văn bản hiển thị',title);form.addRow('Địa chỉ',address)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.button(QDialogButtonBox.StandardButton.Ok).setText('Chèn liên kết');buttons.button(QDialogButtonBox.StandardButton.Cancel).setText('Hủy');form.addRow(buttons)
        def apply():
            try:self.insert_link(title.text(),address.text(),cursor);dialog.accept()
            except ValueError as error:QMessageBox.warning(dialog,'Chưa chèn được',str(error))
        buttons.accepted.connect(apply);buttons.rejected.connect(dialog.reject);(address if label else title).setFocus()
        self._link_dialog_open=True
        try:dialog.exec()
        finally:self._link_dialog_open=False;self._queue_reveal()

    def canInsertFromMimeData(self,source):
        if self.isReadOnly():return False
        if source.hasImage():return True
        if source.hasUrls():
            from PyQt6.QtGui import QImageReader
            if source.urls() and all(url.isLocalFile() and QImageReader(url.toLocalFile()).canRead() for url in source.urls()):return True
        return super().canInsertFromMimeData(source)

    @edit_action
    def insertFromMimeData(self,source):
        if self.isReadOnly():return
        if self.images.mime(source):return
        text=source.text() if source.hasText() else ''
        if re.search(r'^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*$',text,re.MULTILINE):
            from reading_view import render_markdown
            temporary=QTextEdit();render_markdown(temporary,text)
            cursor=self.textCursor()
            insertion_line=cursor.block()
            cursor.insertFragment(QTextDocumentFragment(temporary.document()))
            self.mark_table_insertion_line(insertion_line)
            self.setTextCursor(cursor);temporary.deleteLater()
            return
        # Prefer the actual rich table over link/footnote text from the same clipboard.
        if source.hasHtml() and re.search(r'<table\b',source.html(),re.IGNORECASE):
            self._paste_rich(source);return
        if self.textCursor().hasSelection() and re.fullmatch(r'(?:https?://|mailto:)[^\s]+',text.strip()):
            self.insert_link(self.textCursor().selectedText(),text);return
        if (LINK.search(text) or REFERENCE.search(text)) and self.textCursor().blockFormat().property(QTextFormat.Property.BlockCodeLanguage) is None:
            cursor=QTextCursor(self.textCursor());blocked=self.blockSignals(True);self._loading=True
            try:
                cursor.insertText(normalize_pasted_links(text),QTextCharFormat())
                blocks=[];block=self.document().firstBlock();fence=None
                while block.isValid():
                    mark=re.match(r'^\s*(```+|~~~+)',block.text())
                    if mark:
                        token=mark[1][0];fence=None if fence==token else token
                    elif not fence and (LINK.search(block.text()) or REFERENCE.search(block.text())) and block.blockFormat().property(QTextFormat.Property.BlockCodeLanguage) is None:blocks.append(block)
                    block=block.next()
                for block in reversed(blocks):
                    c=QTextCursor(block)
                    if c.currentTable() or block.textList():
                        self._render_structured_links(block)
                    elif block==cursor.block():
                        fmt=c.blockFormat();fmt.setProperty(RAW,True);c.setBlockFormat(fmt)
                    else:
                        raw=block.text();c.movePosition(QTextCursor.MoveOperation.StartOfBlock);c.movePosition(QTextCursor.MoveOperation.EndOfBlock,QTextCursor.MoveMode.KeepAnchor);c.insertFragment(markdown_fragment(literal_list_markers(raw)));__import__('footnotes').decorate(self.document())
                        fmt=c.blockFormat();fmt.clearProperty(RAW)
                        marker=re.match(r'^ {0,3}(#{1,6})[ \t]+',raw);fmt.setHeadingLevel(len(marker[1]) if marker else 0);c.setBlockFormat(fmt)
                self.setTextCursor(cursor);self._raw_number=cursor.blockNumber() if cursor.blockFormat().property(RAW) else None
            finally:self.blockSignals(blocked);self._loading=False
            self._edited();self.textChanged.emit();return
        self._paste_rich(source)

    def _paste_rich(self,source):
        super().insertFromMimeData(source)
        if self.tables():
            blocked=self.blockSignals(True);self._loading=True
            try:normalize_tables(self.document());self._source_cache=None;self._dirty=True
            finally:self.blockSignals(blocked);self._loading=False

    def _link_at(self,pos):
        anchor=self.anchorAt(pos)
        if anchor:return anchor
        cursor=self.cursorForPosition(pos);block=cursor.block()
        if block.blockFormat().property(RAW):
            for match in REFERENCE.finditer(block.text()):
                if match.start()<=cursor.positionInBlock()<=match.end():return ('vl-footnote-back:' if DEFINE.match(block.text()) else 'vl-footnote:')+__import__('urllib.parse',fromlist=['quote']).quote(match[1],safe='')
            for match in LINK.finditer(block.text()):
                if match.start()<=cursor.positionInBlock()<=match.end():return match[2]
        return ''

    def _table_boundary(self,pos):
        c=self.cursorForPosition(pos);table=c.currentTable()
        if table is None:return None
        rect=self.document().documentLayout().frameBoundingRect(table)
        x=pos.x()+self.horizontalScrollBar().value();y=pos.y()+self.verticalScrollBar().value()
        if not rect.top()<=y<=rect.bottom():return None
        values=table_column_weights(table);total=sum(values);edge=rect.left()
        if not total or rect.width()<=0:return None
        for i in range(table.columns()-1):
            edge+=rect.width()*values[i]/total
            if abs(x-edge)<7:return table,i,rect.width(),values
        if abs(x-rect.right())<7:return table,-1,rect.width(),[table.format().width().rawValue() or 100]
        return None
    def mousePressEvent(self,event):
        self.inline_comments.toolbar.hide()
        self._whole_table_selection=None
        self._word_drag_anchor=None
        if event.button()==Qt.MouseButton.LeftButton and not event.modifiers():
            image=self.images.at(event.position().toPoint())
            if image is not None:self.images.show(image);event.accept();return
            self.images.hide()
        self._link_click=None
        if event.button()==Qt.MouseButton.LeftButton and event.modifiers()&Qt.KeyboardModifier.ControlModifier:
            link=self._link_at(event.position().toPoint())
            if link:self._link_click=(link,event.position().toPoint());event.accept();return
        if event.button()==Qt.MouseButton.LeftButton:
            hit=self._table_boundary(event.position().toPoint())
            if hit:
                self._history_kind=None;self._history_time=0
                self._resize=(*hit,event.position().x());event.accept();return
        super().mousePressEvent(event)
        if event.button()==Qt.MouseButton.LeftButton and not event.modifiers() and not self.textCursor().hasSelection():self._word_drag_anchor=self.textCursor().position()
    def mouseMoveEvent(self,event):
        if self._resize:
            with self.history_action('table-resize',True):return self._resize_table(event)
        link=self._link_at(event.position().toPoint());self.viewport().setToolTip(link)
        self.viewport().setCursor(Qt.CursorShape.PointingHandCursor if link and event.modifiers()&Qt.KeyboardModifier.ControlModifier else Qt.CursorShape.SplitHCursor if self._table_boundary(event.position().toPoint()) else Qt.CursorShape.IBeamCursor)
        super().mouseMoveEvent(event)
        if not event.buttons():self.inline_comments.hover(event.position().toPoint())
        if getattr(self,'_word_drag_anchor',None) is not None and event.buttons()&Qt.MouseButton.LeftButton and not event.modifiers():
            from word_selection import select_words
            select_words(self,self._word_drag_anchor,self.cursorForPosition(event.position().toPoint()).position())

    def mouseDoubleClickEvent(self,event):
        self._word_drag_anchor=None
        super().mouseDoubleClickEvent(event)
        self.inline_comments.show_toolbar()

    def _resize_table(self,event):
        if self._resize:
            table,col,width,values,start=self._resize
            if col==-1:
                f=table.format();f.setWidth(QTextLength(QTextLength.Type.PercentageLength,max(10,min(100,values[0]+(event.position().x()-start)*100/max(1,self.viewport().width())))));table.setFormat(f);event.accept();return
            total=sum(values);delta=(event.position().x()-start)*total/max(1,width)
            updated=list(values);minimum=total*.03;delta=max(minimum-values[col],min(values[col+1]-minimum,delta))
            updated[col]+=delta;updated[col+1]-=delta;self.set_table_widths(table,updated);event.accept();return
        link=self._link_at(event.position().toPoint());self.viewport().setToolTip(link)
        self.viewport().setCursor(Qt.CursorShape.PointingHandCursor if link and event.modifiers()&Qt.KeyboardModifier.ControlModifier else Qt.CursorShape.SplitHCursor if self._table_boundary(event.position().toPoint()) else Qt.CursorShape.IBeamCursor)
        super().mouseMoveEvent(event)
    def mouseReleaseEvent(self,event):
        if getattr(self,'_link_click',None):
            link,start=self._link_click;self._link_click=None
            if (event.position().toPoint()-start).manhattanLength()<5:
                if link.startswith('vl-footnote'):self.setTextCursor(self.cursorForPosition(start))
                self.linkActivated.emit(QUrl(link))
            event.accept();return
        if self._resize:self._resize=None;event.accept();return
        super().mouseReleaseEvent(event)
        if getattr(self,'_word_drag_anchor',None) is not None and event.button()==Qt.MouseButton.LeftButton and not event.modifiers() and self.textCursor().hasSelection():
            from word_selection import select_words
            select_words(self,self._word_drag_anchor,self.cursorForPosition(event.position().toPoint()).position())
        self._word_drag_anchor=None
        if self.highlight_mode and event.button()==Qt.MouseButton.LeftButton:self.paint_highlight()
        if event.button()==Qt.MouseButton.LeftButton:self.inline_comments.show_toolbar()

    def contextMenu(self):
        from icons import icon
        menu=QMenu(self);menu.setStyleSheet('QMenu {padding:7px; border:1px solid #48434d; border-radius:8px;} QMenu::item {padding:7px 28px 7px 24px;}')
        formatting=menu.addMenu(icon('format'),'Định dạng');paragraph=menu.addMenu(icon('paragraph'),'Đoạn văn');insert=menu.addMenu(icon('insert'),'Chèn')
        highlight_label='Bỏ tô sáng' if self.selection_has_highlight() else 'Tô sáng'
        for label,marker in [('In đậm','**'),('In nghiêng','*'),('Gạch chân','<u>'),('Gạch bỏ','~~'),(highlight_label,'=='),('Mã nội dòng','`')]:formatting.addAction(label,lambda checked=False,m=marker:self.wrap(m))
        for level in range(1,7):paragraph.addAction('Tiêu đề '+str(level),lambda checked=False,n=level:self.heading(n))
        paragraph.addAction('Văn bản thường',lambda:self.heading(0));paragraph.addSeparator()
        paragraph.addAction('Danh sách gạch đầu dòng',lambda:self.make_list());paragraph.addAction('Danh sách đánh số',lambda:self.make_list(True));paragraph.addAction('Danh sách công việc',lambda:self.make_list(task=True));paragraph.addAction('Trích dẫn',self.quote)
        paragraph.addAction('Tăng thụt dòng',self.indent);paragraph.addAction('Giảm thụt dòng',lambda:self.indent(True))
        insert.addAction('Ảnh…',self.images.choose_file)
        if self.images.image_format() is not None:
            menu.addAction('Kích thước ảnh…',self.images.resize_dialog);menu.addAction('Xóa ảnh khỏi ghi chú',self.images.remove)
        table=insert.addMenu('Bảng');table.aboutToShow.connect(lambda:self._fill_table_menu(table))
        link=insert.addAction('Liên kết…',self.insert_link_dialog);link.setShortcut(QKeySequence('Ctrl+K'))
        footnote=insert.addAction('Chú thích cuối trang',self.insert_footnote);footnote.setShortcut(QKeySequence('Ctrl+Alt+F'))
        insert.addAction('Đường phân cách',lambda:self.textCursor().insertHtml('<hr>'))
        menu.addSeparator();selected=self.textCursor().hasSelection();editable=not self.isReadOnly()
        if self.textCursor().currentTable() is not None:
            clear=menu.addAction('Chỉ xóa nội dung đã chọn (giữ khung bảng)',lambda:self.clear_selected_contents());clear.setEnabled(selected and editable)
            for title,operation in [('Xóa hàng đã chọn','row-delete'),('Xóa cột đã chọn','column-delete'),('Xóa toàn bộ bảng','delete')]:
                action=menu.addAction(icon('trash'),title);action.setEnabled(editable);action.triggered.connect(lambda checked=False,op=operation:self.table_operation(op))
            menu.addSeparator()
        for label,callback,enabled,key in [('Cắt',self.cut,selected and editable,'Ctrl+X'),('Sao chép',self.copy,selected,'Ctrl+C'),('Xóa phần đã chọn',self.delete_selection,selected and editable,'Delete'),('Dán',self.paste,editable and self.canPaste(),'Ctrl+V'),('Dán dưới dạng văn bản thuần',self.paste_plain,editable and bool(QApplication.clipboard().text()),'Ctrl+Shift+V'),('Chọn tất cả',self.selectAll,True,'Ctrl+A')]:
            glyph={'Cắt':'cut','Sao chép':'copy','Xóa phần đã chọn':'trash','Dán':'paste','Dán dưới dạng văn bản thuần':'plain-paste','Chọn tất cả':'select-all'}[label]
            a=menu.addAction(icon(glyph),label);a.setShortcut(QKeySequence(key));a.setEnabled(enabled);a.triggered.connect(lambda checked=False,fn=callback:fn())
        return menu
    def _fill_table_menu(self,menu):
        menu.clear();self._table_submenu=self.table_menu()
        for a in self._table_submenu.actions():menu.addAction(a)
    def contextMenuEvent(self,event):
        image=self.images.at(event.pos())
        if image is not None:self.images.show(image)
        else:self.images.hide()
        self.contextMenu().exec(event.globalPos())
    @edit_action
    def paste_plain(self):
        if self.isReadOnly():return
        from plain_table_paste import table_fragment
        mime=QApplication.clipboard().mimeData();fragment=table_fragment(mime)
        if fragment is not None:
            cursor=self.textCursor();cursor.removeSelectedText()
            if cursor.block().text().strip():cursor.insertBlock()
            insertion_line=cursor.block()
            cursor.insertFragment(fragment)
            self.mark_table_insertion_line(insertion_line)
            self.setTextCursor(cursor)
            from reading_view import apply_spacing
            normalize_tables(self.document());apply_spacing(self)
            return
        text='\n'.join(line for line in mime.text().splitlines() if line.strip())
        if text:self.insertPlainText(text)
    def event(self,event):
        if event.type()==QEvent.Type.ShortcutOverride and event.modifiers()&Qt.KeyboardModifier.ControlModifier and event.key() in (Qt.Key.Key_Z,Qt.Key.Key_Y):
            event.accept();return True
        return super().event(event)

    @edit_action
    def cut(self):super().cut()

    def inputMethodEvent(self,event):
        with self.history_action('ime',True):super().inputMethodEvent(event)

    def insertPlainText(self,text):
        with self.history_action('insert'):
            start=self.textCursor().selectionStart()
            super().insertPlainText(text)
            end=self.textCursor().position();block=self.document().findBlock(start)
            from reading_view import apply_spacing
            while block.isValid() and block.position()<=end:
                apply_spacing(self,block);block=block.next()

    def keyPressEvent(self,event):
        if self.isReadOnly():
            super().keyPressEvent(event)
            return
        ctrl=bool(event.modifiers()&Qt.KeyboardModifier.ControlModifier)
        if ctrl and event.key() in (Qt.Key.Key_Z,Qt.Key.Key_Y):
            self.redo() if event.key()==Qt.Key.Key_Y or event.modifiers()&Qt.KeyboardModifier.ShiftModifier else self.undo()
            return
        if event.key()==Qt.Key.Key_Backspace:kind='backspace'
        elif event.key()==Qt.Key.Key_Delete:kind='delete'
        elif event.text() and not ctrl and not event.text().isspace():kind='typing'
        else:kind='command'
        group=kind in ('typing','backspace','delete') and not self.textCursor().hasSelection()
        with self.history_action(kind,group):self._keyPressEvent(event)

    def _keyPressEvent(self,event):
        ctrl=bool(event.modifiers()&Qt.KeyboardModifier.ControlModifier)
        if event.key() in (Qt.Key.Key_Backspace,Qt.Key.Key_Delete) and not event.modifiers() and self.delete_selected_table():return
        from table_spacing import TABLE_SPACER,near_table,ordinary_empty
        cursor=self.textCursor();block=cursor.block()
        if not ctrl and not cursor.hasSelection() and not cursor.currentTable():
            if event.key() in (Qt.Key.Key_Backspace,Qt.Key.Key_Delete) and ordinary_empty(block) and near_table(block):
                fmt=block.blockFormat();fmt.setProperty(TABLE_SPACER,True);cursor.setBlockFormat(fmt)
                from reading_view import apply_spacing
                apply_spacing(self,block)
                cursor.movePosition(QTextCursor.MoveOperation.PreviousBlock if event.key()==Qt.Key.Key_Backspace else QTextCursor.MoveOperation.NextBlock)
                self.setTextCursor(cursor);return
            if event.key() in (Qt.Key.Key_Return,Qt.Key.Key_Enter) and block.blockFormat().property(TABLE_SPACER):
                fmt=block.blockFormat();fmt.clearProperty(TABLE_SPACER);cursor.setBlockFormat(fmt)
                from reading_view import apply_spacing
                apply_spacing(self,block)
        if ctrl:
            key=event.key()
            if key==Qt.Key.Key_F and event.modifiers()&Qt.KeyboardModifier.AltModifier:self.insert_footnote();return
            if key==Qt.Key.Key_K:self.insert_link_dialog();return
            if key==Qt.Key.Key_Z:
                self.redo() if event.modifiers()&Qt.KeyboardModifier.ShiftModifier else self.undo();return
            if key==Qt.Key.Key_Y:self.redo();return
            if key in (Qt.Key.Key_B,Qt.Key.Key_I):self.wrap('**' if key==Qt.Key.Key_B else '*');return
            if Qt.Key.Key_1<=key<=Qt.Key.Key_6:self.heading(key-Qt.Key.Key_1+1);return
            if key==Qt.Key.Key_V and event.modifiers()&Qt.KeyboardModifier.ShiftModifier:self.paste_plain();return
        if event.key() in (Qt.Key.Key_Tab,Qt.Key.Key_Backtab) and not ctrl and not self.textCursor().currentTable():
            self.indent(event.key()==Qt.Key.Key_Backtab or bool(event.modifiers()&Qt.KeyboardModifier.ShiftModifier));return
        # Markdown being edited directly on the active paragraph gets list continuation.
        if event.key() in (Qt.Key.Key_Return,Qt.Key.Key_Enter) and not event.modifiers():
            c=self.textCursor()
            rule=re.fullmatch(r' {0,3}(?:(?:_ *){3,}|(?:- *){3,}|(?:\* *){3,})',c.block().text())
            if (rule and c.atBlockEnd() and not c.hasSelection() and not c.currentTable()
                    and c.blockFormat().property(QTextFormat.Property.BlockCodeLanguage) is None):
                c.beginEditBlock()
                c.movePosition(QTextCursor.MoveOperation.StartOfBlock);c.movePosition(QTextCursor.MoveOperation.EndOfBlock,QTextCursor.MoveMode.KeepAnchor)
                c.removeSelectedText()
                fmt=QTextBlockFormat()
                fmt.setProperty(QTextFormat.Property.BlockTrailingHorizontalRulerWidth,
                                QTextLength(QTextLength.Type.PercentageLength,100))
                c.setBlockFormat(fmt)
                c.insertBlock(QTextBlockFormat(),QTextCharFormat())
                c.endEditBlock()
                self.setTextCursor(c)
                return
            if not c.currentTable() and c.blockFormat().property(QTextFormat.Property.BlockCodeLanguage) is None:
                fmt=c.blockFormat();char=c.charFormat()
                if not c.block().text().strip() and (has_source_markup(c.block()) or char.fontWeight()>=QFont.Weight.Bold or char.fontItalic() or char.fontUnderline() or char.fontStrikeOut() or (char.background().style()!=Qt.BrushStyle.NoBrush and char.background().color().alpha()>0) or fmt.headingLevel() or c.currentList() or fmt.indent()):
                    listing=c.currentList()
                    if listing:listing.remove(c.block())
                    c.setBlockFormat(QTextBlockFormat());c.setBlockCharFormat(QTextCharFormat());self.setTextCursor(c);self.setCurrentCharFormat(QTextCharFormat());return
                listing=c.currentList()
                c.insertBlock(QTextBlockFormat(),char)
                if listing and c.currentList():c.currentList().remove(c.block())
                self.setTextCursor(c);return
        super().keyPressEvent(event)

class FormattingToolbar(QWidget):
    def __init__(self,editor):
        super().__init__();self.editor=editor;layout=QHBoxLayout(self);layout.setContentsMargins(0,0,0,0);layout.setSpacing(1);self.buttons={}
        for label,tip,callback in [('B','In đậm · Ctrl+B',lambda:editor.wrap('**')),('I','In nghiêng · Ctrl+I',lambda:editor.wrap('*')),('U','Gạch chân',lambda:editor.wrap('<u>')),('S̶','Gạch bỏ',lambda:editor.wrap('~~')),('▰','Tô sáng',lambda:editor.wrap('==')),('•','Danh sách',lambda:editor.make_list()),('1.','Đánh số',lambda:editor.make_list(True)),('↗','Chèn liên kết · Ctrl+K',editor.insert_link_dialog),('x¹','Chú thích cuối trang · Ctrl+Alt+F',editor.insert_footnote),('▧','Chèn ảnh',editor.images.choose_file)]:
            b=QToolButton();b.setText(label);b.setToolTip(tip);b.setFixedSize(27,27);b.setFocusPolicy(Qt.FocusPolicy.NoFocus);b.clicked.connect(callback);layout.addWidget(b);self.buttons[label]=b
        highlight=self.buttons['▰'];highlight.clicked.disconnect();highlight.setCheckable(True)
        highlight.setChecked(editor.highlight_mode);highlight.setToolTip('Bút tô sáng · Bật rồi kéo chọn văn bản · Bấm lại để tắt')
        highlight.setStyleSheet('QToolButton:checked { background: #7755aa; color: white; border: 1px solid #b49ae8; border-radius: 3px; }')
        highlight.toggled.connect(editor.set_highlight_mode);editor.highlightModeChanged.connect(highlight.setChecked)
        self.headings=QComboBox();self.headings.addItems(['Đoạn văn','H1','H2','H3','H4','H5','H6']);self.headings.setFixedWidth(87);self.headings.setToolTip('Cấp tiêu đề');self.headings.activated.connect(editor.heading);layout.addWidget(self.headings)
        self.table=QToolButton();self.table.setText('▦ Bảng');self.table.setToolTip('Tạo / bố trí bảng');self.table.setFocusPolicy(Qt.FocusPolicy.NoFocus);self.table.clicked.connect(self.show_table);layout.addWidget(self.table)
        editor.cursorPositionChanged.connect(self.refresh);editor.textChanged.connect(self.refresh)
    def refresh(self):
        table=self.editor.textCursor().currentTable();self.table.setText('▦ Bố trí' if table else '▦ Bảng')
        from heading_folding import heading_level
        level=heading_level(self.editor.textCursor().block());self.headings.setCurrentIndex(max(0,min(6,level)))
    def show_table(self):self.editor.table_menu().exec(self.table.mapToGlobal(self.table.rect().bottomLeft()))
