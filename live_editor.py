"""Visual Markdown editor with contextual source reveal and editable tables.

The document is a view. Presentation-only source reveal never modifies the
Markdown model, triggers autosave, or enters the source undo history.
"""
import re,json,time
from PyQt6.QtCore import Qt,QTimer,QPoint
from PyQt6.QtGui import (QTextCursor,QTextCharFormat,QTextBlockFormat,QFont,QColor,
 QTextDocumentFragment,QTextFormat,QTextListFormat,QTextTableFormat,QTextLength,QAction,QKeySequence)
from PyQt6.QtWidgets import (QTextEdit,QMenu,QInputDialog,QApplication,QTableWidget,
 QWidgetAction,QToolButton,QWidget,QHBoxLayout,QComboBox)
RAW=int(QTextFormat.Property.UserProperty)+51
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
        if fmt.fontFixedPitch():value='`'+value.replace('`','\\`')+'`'
        else:
            value=_escape(value)
            if fmt.fontWeight()>=QFont.Weight.Bold:value='**'+value+'**'
            if fmt.fontItalic():value='*'+value+'*'
            if fmt.fontUnderline():value='<u>'+value+'</u>'
            if fmt.fontStrikeOut():value='~~'+value+'~~'
            if fmt.background().style()!=Qt.BrushStyle.NoBrush and fmt.background().color().alpha()>0:value='=='+value+'=='
        if fmt.isAnchor() and fmt.anchorHref():value='['+value+']('+fmt.anchorHref()+')'
        if fmt.isImageFormat():
            image=fmt.toImageFormat();value='![]('+image.name()+')'
        out.append(value)
    return ''.join(out)

class LiveEditor(QTextEdit):
    def __init__(self,text='',parent=None):
        super().__init__(parent);self.setAcceptRichText(True);self.setUndoRedoEnabled(False)
        self._loading=False;self._original='';self._dirty=False;self._states=[];self._state_index=0;self._history_time=0
        self._resize=None;self._raw_number=None;self._hidden=[]
        self.setMouseTracking(True);self.setTabStopDistance(28)
        self.setPlaceholderText('Viết nội dung ở đây…')
        self.setPlainText(text)
        self.textChanged.connect(self._edited)
        self.cursorPositionChanged.connect(self._queue_reveal)
        self._reveal_timer=QTimer(self);self._reveal_timer.setSingleShot(True);self._reveal_timer.timeout.connect(self.refresh_cursor_blocks)

    def setPlainText(self,text):
        text=str(text);blocked=self.blockSignals(True);self._loading=True
        self._original=text;self._dirty=False;self._raw_number=None
        widths=WIDTHS.search(text)
        visible=WIDTHS.sub('',text)
        visible,self._hidden=hide_wikilinks(visible)
        visible=re.sub(r'==(.+?)==',r'<span style="background-color:#665522">\1</span>',visible)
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
        self.document().setModified(False);self._loading=False;self.blockSignals(blocked)
        self._states=[text];self._state_index=0;self._history_time=0
        if not blocked:
            self._loading=True;self.textChanged.emit();self._loading=False

    def tables(self):
        from PyQt6.QtGui import QTextTable
        return [f for f in self.document().rootFrame().childFrames() if isinstance(f,QTextTable)]

    def _serialize(self):
        lines=[];block=self.document().firstBlock();visited=set();list_numbers={}
        widths=[]
        while block.isValid():
            cursor=QTextCursor(block);table=cursor.currentTable()
            if table:
                if table.firstPosition() in visited:block=block.next();continue
                visited.add(table.firstPosition());rows=[]
                for row in range(table.rows()):
                    values=[]
                    for col in range(table.columns()):
                        cell=table.cellAt(row,col);b=cell.firstCursorPosition().block();parts=[]
                        while b.isValid() and b.position()<cell.lastCursorPosition().position():parts.append(inline_source(b));b=b.next()
                        values.append('<br>'.join(parts).replace('\n','<br>'))
                    rows.append('| '+' | '.join(values)+' |')
                if rows:
                    lines.append(rows[0]);lines.append('| '+' | '.join(['---']*table.columns())+' |');lines.extend(rows[1:])
                constraints=table.format().columnWidthConstraints()
                widths.append({'columns':[round(c.rawValue(),3) for c in constraints] if constraints else [100/table.columns()]*table.columns(),'width':table.format().width().rawValue() or 100})
                block=self.document().findBlock(table.lastPosition()).next();continue
            text=inline_source(block);fmt=block.blockFormat();level=fmt.headingLevel();listing=block.textList()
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
                    text=re.sub(r'^(\s*\d+)\.',r'\1\\.',text)
                    text=re.sub(r'^(\s*)([-+>] )',r'\1\\\2',text)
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
        return result

    def toPlainText(self):
        return self._serialize() if self._dirty else self._original

    def visibleText(self):return QTextEdit.toPlainText(self)

    def _edited(self):
        if self._loading:return
        self._dirty=True
        cursor=self.textCursor();block=cursor.block();fmt=block.blockFormat()
        syntax=re.search(r'(\*\*.+?\*\*|==.+?==|~~.+?~~|<u>|^#{1,6} |\\[.\*\[\]])',block.text())
        if syntax and not cursor.currentTable() and not block.textList() and fmt.property(QTextFormat.Property.BlockCodeLanguage) is None:
            blocked=self.blockSignals(True);self._loading=True
            fmt.setProperty(RAW,True);cursor.setBlockFormat(fmt);self._raw_number=block.blockNumber()
            self._loading=False;self.blockSignals(blocked)
        value=self._serialize();now=time.monotonic()
        if self._states and value==self._states[self._state_index]:return
        if now-self._history_time<.5 and self._state_index>0:
            self._states=self._states[:self._state_index+1];self._states[-1]=value
        else:
            self._states=self._states[:self._state_index+1]+[value];self._state_index+=1
            if len(self._states)>150:self._states.pop(0);self._state_index-=1
        self._history_time=now

    def _history_step(self,step):
        index=self._state_index+step
        if not 0<=index<len(self._states):return
        states=list(self._states);text=states[index];self.setPlainText(text)
        self._states=states;self._state_index=index;self._history_time=0
        self.document().setModified(True)
    def undo(self):self._history_step(-1)
    def redo(self):self._history_step(1)

    def _queue_reveal(self):
        if hasattr(self,'_reveal_timer') and not self._loading:self._reveal_timer.start(25)

    def refresh_cursor_blocks(self):
        if self._loading:return
        cursor=self.textCursor()
        if cursor.hasSelection():return
        number=cursor.blockNumber();offset=cursor.positionInBlock()
        if number==self._raw_number and self.hasFocus():return
        old=self._raw_number;self._raw_number=None
        self._loading=True;blocked=self.blockSignals(True);was_modified=self.document().isModified()
        try:
            if old is not None:
                block=self.document().findBlockByNumber(old)
                if block.isValid() and block.blockFormat().property(RAW):
                    raw=block.text();c=QTextCursor(block);c.select(QTextCursor.SelectionType.BlockUnderCursor)
                    c.insertFragment(QTextDocumentFragment.fromMarkdown(raw))
                    fmt=c.blockFormat();fmt.clearProperty(RAW);c.setBlockFormat(fmt)
            target=self.document().findBlockByNumber(number)
            if not target.isValid():return
            c=QTextCursor(target);fmt=c.blockFormat()
            if fmt.property(RAW):self._raw_number=number
            if self.hasFocus() and not c.currentTable() and not target.textList() and fmt.property(QTextFormat.Property.BlockCodeLanguage) is None:
                source=inline_source(target)
                if fmt.headingLevel():source='#'*fmt.headingLevel()+' '+source
                if source!=target.text():
                    c.select(QTextCursor.SelectionType.BlockUnderCursor);c.insertText(source,QTextCharFormat())
                    f=QTextBlockFormat();f.setProperty(RAW,True);c.setBlockFormat(f);self._raw_number=number
            target=self.document().findBlockByNumber(number);c=QTextCursor(target)
            c.setPosition(min(target.position()+offset,target.position()+target.length()-1));self.setTextCursor(c)
        finally:
            self.document().setModified(was_modified);self.blockSignals(blocked);self._loading=False

    def focusInEvent(self,event):super().focusInEvent(event);self._queue_reveal()
    def focusOutEvent(self,event):
        super().focusOutEvent(event)
        # Leaving for toolbar must preserve a selected range.
        if not self.textCursor().hasSelection():self._reveal_timer.start(25)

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
        elif kind=='highlight':fmt.setBackground(QColor('#665522') if current.background().style()==Qt.BrushStyle.NoBrush else Qt.GlobalColor.transparent)
        elif kind=='code':fmt.setFontFixedPitch(not current.fontFixedPitch())
        cursor.mergeCharFormat(fmt);self.mergeCurrentCharFormat(fmt)
    def wrap(self,marker):
        self._format({'**':'bold','*':'italic','<u>':'underline','~~':'strike','==':'highlight','`':'code'}[marker])
    def heading(self,level):
        self._history_time=0;c=self.textCursor();fmt=c.blockFormat()
        if fmt.property(RAW):
            c.select(QTextCursor.SelectionType.BlockUnderCursor);c.insertText(re.sub(r'^#{1,6}\s+','',c.selectedText()));fmt=QTextBlockFormat();self._raw_number=None
        fmt.setHeadingLevel(level);c.setBlockFormat(fmt)
        char=QTextCharFormat();char.setFontWeight(QFont.Weight.Bold if level else QFont.Weight.Normal);char.setFontPointSize([15,24,21,18,16,15,14][level]);c.mergeBlockCharFormat(char)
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
    def make_list(self,ordered=False,task=False):
        self._history_time=0;c=self.textCursor()
        if c.blockFormat().property(RAW):
            c.select(QTextCursor.SelectionType.BlockUnderCursor);c.insertText(('1. ' if ordered else '- ')+('[ ] ' if task else '')+c.selectedText());return
        fmt=QTextListFormat();fmt.setStyle(QTextListFormat.Style.ListDecimal if ordered else QTextListFormat.Style.ListDisc);fmt.setIndent(1);c.createList(fmt)
        if task:
            b=c.blockFormat();b.setMarker(QTextBlockFormat.MarkerType.Unchecked);c.setBlockFormat(b)
    def quote(self):
        c=self.textCursor()
        if c.blockFormat().property(RAW):
            c.select(QTextCursor.SelectionType.BlockUnderCursor);c.insertText('> '+c.selectedText());return
        f=c.blockFormat();f.setProperty(QTextFormat.Property.BlockQuoteLevel,1);c.setBlockFormat(f)

    def set_table_widths(self,table,values):
        if len(values)!=table.columns() or any(not isinstance(x,(float,int)) or not 0<x<=10000 for x in values):return
        total=sum(values);f=table.format()
        if not f.width().rawValue():f.setWidth(QTextLength(QTextLength.Type.PercentageLength,100))
        f.setColumnWidthConstraints([QTextLength(QTextLength.Type.PercentageLength,x/total*100) for x in values]);table.setFormat(f)
    def insert_table(self,rows=3,columns=3):
        self._history_time=0;c=self.textCursor();fmt=QTextTableFormat();fmt.setHeaderRowCount(1);fmt.setBorder(1);fmt.setCellPadding(7);fmt.setCellSpacing(0);fmt.setBorderBrush(QColor('#736d7c'))
        table=c.insertTable(rows,columns,fmt);self.set_table_widths(table,[100/columns]*columns);self.setTextCursor(table.cellAt(0,0).firstCursorPosition());self.setFocus();return table
    def table_operation(self,op):
        c=self.textCursor();table=c.currentTable()
        if table is None:return
        cell=table.cellAt(c);self._history_time=0
        if op=='row-add':table.insertRows(cell.row()+1,1)
        elif op=='column-add':table.insertColumns(cell.column()+1,1);self.set_table_widths(table,[1]*table.columns())
        elif op=='row-delete':table.removeRows(cell.row(),1)
        elif op=='column-delete':table.removeColumns(cell.column(),1)
        elif op=='equal':self.set_table_widths(table,[1]*table.columns())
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
        elif op=='delete':c.setPosition(table.firstPosition()-1);c.setPosition(table.lastPosition()+1,QTextCursor.MoveMode.KeepAnchor);c.removeSelectedText()
    def table_menu(self):
        menu=QMenu(self)
        grid=QTableWidget(6,8);grid.setFixedSize(225,165);grid.horizontalHeader().hide();grid.verticalHeader().hide();grid.setMouseTracking(True);grid.setToolTip('Chọn số hàng × cột')
        for i in range(8):grid.setColumnWidth(i,26)
        for i in range(6):grid.setRowHeight(i,24)
        action=QWidgetAction(menu);action.setDefaultWidget(grid);menu.addAction(action)
        grid.cellEntered.connect(lambda r,c:grid.setToolTip(str(r+1)+' hàng × '+str(c+1)+' cột'))
        grid.cellClicked.connect(lambda r,c:(self.insert_table(r+1,c+1),menu.close()))
        if self.textCursor().currentTable():
            menu.addSeparator()
            for label,op in [('Thêm hàng bên dưới','row-add'),('Thêm cột bên phải','column-add'),('Xóa hàng','row-delete'),('Xóa cột','column-delete'),('Chọn hàng','select-row'),('Chọn cột','select-column'),('Chọn bảng','select-table'),('Chia đều độ rộng cột','equal'),('Độ rộng bảng…','table-width'),('Độ rộng cột…','column-width'),('Xóa bảng','delete')]:menu.addAction(label,lambda checked=False,o=op:self.table_operation(o))
        return menu

    def _table_boundary(self,pos):
        c=self.cursorForPosition(pos);table=c.currentTable()
        if table is None:return None
        rect=self.document().documentLayout().frameBoundingRect(table)
        x=pos.x()+self.horizontalScrollBar().value();y=pos.y()+self.verticalScrollBar().value()
        if not rect.top()<=y<=rect.bottom():return None
        cols=table.format().columnWidthConstraints();values=[v.rawValue() for v in cols] if len(cols)==table.columns() else [1]*table.columns();total=sum(values);edge=rect.left()
        for i in range(table.columns()-1):
            edge+=rect.width()*values[i]/total
            if abs(x-edge)<7:return table,i,rect.width(),values
        if abs(x-rect.right())<7:return table,-1,rect.width(),[table.format().width().rawValue() or 100]
        return None
    def mousePressEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton:
            hit=self._table_boundary(event.position().toPoint())
            if hit:self._resize=(*hit,event.position().x());event.accept();return
        super().mousePressEvent(event)
    def mouseMoveEvent(self,event):
        if self._resize:
            table,col,width,values,start=self._resize
            if col==-1:
                f=table.format();f.setWidth(QTextLength(QTextLength.Type.PercentageLength,max(10,min(100,values[0]+(event.position().x()-start)*100/max(1,self.viewport().width())))));table.setFormat(f);event.accept();return
            total=sum(values);delta=(event.position().x()-start)*total/max(1,width)
            updated=list(values);minimum=total*.03;delta=max(minimum-values[col],min(values[col+1]-minimum,delta))
            updated[col]+=delta;updated[col+1]-=delta;self.set_table_widths(table,updated);event.accept();return
        self.viewport().setCursor(Qt.CursorShape.SplitHCursor if self._table_boundary(event.position().toPoint()) else Qt.CursorShape.IBeamCursor)
        super().mouseMoveEvent(event)
    def mouseReleaseEvent(self,event):
        if self._resize:self._resize=None;event.accept();return
        super().mouseReleaseEvent(event)

    def contextMenu(self):
        from icons import icon
        menu=QMenu(self);menu.setStyleSheet('QMenu {padding:7px; border:1px solid #48434d; border-radius:8px;} QMenu::item {padding:7px 28px 7px 24px;}')
        formatting=menu.addMenu(icon('format'),'Định dạng');paragraph=menu.addMenu(icon('paragraph'),'Đoạn văn');insert=menu.addMenu(icon('insert'),'Chèn')
        for label,marker in [('In đậm','**'),('In nghiêng','*'),('Gạch chân','<u>'),('Gạch bỏ','~~'),('Tô sáng','=='),('Mã nội dòng','`')]:formatting.addAction(label,lambda checked=False,m=marker:self.wrap(m))
        for level in range(1,7):paragraph.addAction('Tiêu đề '+str(level),lambda checked=False,n=level:self.heading(n))
        paragraph.addAction('Văn bản thường',lambda:self.heading(0));paragraph.addSeparator()
        paragraph.addAction('Danh sách gạch đầu dòng',lambda:self.make_list());paragraph.addAction('Danh sách đánh số',lambda:self.make_list(True));paragraph.addAction('Danh sách công việc',lambda:self.make_list(task=True));paragraph.addAction('Trích dẫn',self.quote)
        paragraph.addAction('Tăng thụt dòng',self.indent);paragraph.addAction('Giảm thụt dòng',lambda:self.indent(True))
        table=insert.addMenu('Bảng');table.aboutToShow.connect(lambda:self._fill_table_menu(table))
        insert.addAction('Đường phân cách',lambda:self.textCursor().insertHtml('<hr>'))
        menu.addSeparator();selected=self.textCursor().hasSelection();editable=not self.isReadOnly()
        for label,callback,enabled,key in [('Cắt',self.cut,selected and editable,'Ctrl+X'),('Sao chép',self.copy,selected,'Ctrl+C'),('Dán',self.paste,editable and self.canPaste(),'Ctrl+V'),('Dán dưới dạng văn bản thuần',self.paste_plain,editable and bool(QApplication.clipboard().text()),'Ctrl+Shift+V'),('Chọn tất cả',self.selectAll,True,'Ctrl+A')]:
            glyph={'Cắt':'cut','Sao chép':'copy','Dán':'paste','Dán dưới dạng văn bản thuần':'plain-paste','Chọn tất cả':'select-all'}[label]
            a=menu.addAction(icon(glyph),label);a.setShortcut(QKeySequence(key));a.setEnabled(enabled);a.triggered.connect(callback)
        return menu
    def _fill_table_menu(self,menu):
        menu.clear();self._table_submenu=self.table_menu()
        for a in self._table_submenu.actions():menu.addAction(a)
    def contextMenuEvent(self,event):self.contextMenu().exec(event.globalPos())
    def paste_plain(self):self.insertPlainText(QApplication.clipboard().text())
    def keyPressEvent(self,event):
        ctrl=bool(event.modifiers()&Qt.KeyboardModifier.ControlModifier)
        if ctrl:
            key=event.key()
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
            c=self.textCursor();match=re.match(r'^(\s*)([-*+] |\d+[.)] )(\[[ xX]\] )?(.*)$',c.block().text())
            if match and c.atBlockEnd() and not c.currentTable() and not c.currentList():
                indent,bullet,task,body=match.groups()
                if not body.strip():c.select(QTextCursor.SelectionType.BlockUnderCursor);c.removeSelectedText()
                else:
                    if bullet[0].isdigit():bullet=re.sub(r'\d+',lambda m:str(int(m[0])+1),bullet,count=1)
                    c.insertText('\n'+indent+bullet+('[ ] ' if task else ''))
                self.setTextCursor(c);return
        super().keyPressEvent(event)

class FormattingToolbar(QWidget):
    def __init__(self,editor):
        super().__init__();self.editor=editor;layout=QHBoxLayout(self);layout.setContentsMargins(0,0,0,0);layout.setSpacing(1);self.buttons={}
        for label,tip,callback in [('B','In đậm · Ctrl+B',lambda:editor.wrap('**')),('I','In nghiêng · Ctrl+I',lambda:editor.wrap('*')),('U','Gạch chân',lambda:editor.wrap('<u>')),('S̶','Gạch bỏ',lambda:editor.wrap('~~')),('▰','Tô sáng',lambda:editor.wrap('==')),('•','Danh sách',lambda:editor.make_list()),('1.','Đánh số',lambda:editor.make_list(True))]:
            b=QToolButton();b.setText(label);b.setToolTip(tip);b.setFixedSize(27,27);b.setFocusPolicy(Qt.FocusPolicy.NoFocus);b.clicked.connect(callback);layout.addWidget(b);self.buttons[label]=b
        self.headings=QComboBox();self.headings.addItems(['Đoạn văn','H1','H2','H3','H4','H5','H6']);self.headings.setFixedWidth(87);self.headings.setToolTip('Cấp tiêu đề');self.headings.activated.connect(editor.heading);layout.addWidget(self.headings)
        self.table=QToolButton();self.table.setText('▦ Bảng');self.table.setToolTip('Tạo / bố trí bảng');self.table.setFocusPolicy(Qt.FocusPolicy.NoFocus);self.table.clicked.connect(self.show_table);layout.addWidget(self.table)
        editor.cursorPositionChanged.connect(self.refresh);editor.textChanged.connect(self.refresh)
    def refresh(self):
        table=self.editor.textCursor().currentTable();self.table.setText('▦ Bố trí' if table else '▦ Bảng')
        level=self.editor.textCursor().blockFormat().headingLevel();self.headings.setCurrentIndex(max(0,min(6,level)))
    def show_table(self):self.editor.table_menu().exec(self.table.mapToGlobal(self.table.rect().bottomLeft()))
