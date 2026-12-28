"""Markdown rendering with explicit source blank-line preservation."""
import re,math
from PyQt6.QtGui import QTextDocument,QTextDocumentFragment,QTextCursor,QTextBlockFormat,QTextCharFormat,QTextFormat,QTextLength,QTextTable,QColor

def document_tables(document):
    result=[]
    def visit(frame):
        for child in frame.childFrames():
            if isinstance(child,QTextTable):result.append(child)
            visit(child)
    visit(document.rootFrame());return result

def table_column_weights(table):
    constraints=table.format().columnWidthConstraints()
    values=[float(c.rawValue()) for c in constraints]
    if len(values)!=table.columns() or any(not math.isfinite(v) or v<=0 for v in values):return [1.0]*table.columns()
    return values

def normalize_tables(document):
    for table in document_tables(document):
        fmt=table.format();values=table_column_weights(table);total=sum(values)
        if not total:continue
        fmt.setColumnWidthConstraints([QTextLength(QTextLength.Type.PercentageLength,v/total*100) for v in values])
        if not math.isfinite(fmt.width().rawValue()) or fmt.width().rawValue()<=0:fmt.setWidth(QTextLength(QTextLength.Type.PercentageLength,100))
        fmt.setBorder(1);fmt.setBorderBrush(QColor('#736d7c'));fmt.setCellPadding(7);fmt.setCellSpacing(0)
        table.setFormat(fmt)

def literal_list_markers(text):
    lines=[];fence=None
    for line in text.split('\n'):
        mark=re.match(r'^\s*(```+|~~~+)',line)
        if mark:
            token=mark[1][0];fence=None if fence==token else token
        elif not fence and not re.fullmatch(r' {0,3}(?:(?:_ *){3,}|(?:- *){3,}|(?:\* *){3,})',line):
            line=re.sub(r'^( {0,3})(\d+)([.)])(?= )',lambda m:m[1]+m[2]+chr(92)+m[3],line)
            line=re.sub(r'^( {0,3})([-+*])(?= )',lambda m:m[1]+chr(92)+m[2],line)
        lines.append(line)
    return '\n'.join(lines)


def prepare_table_breaks(source):
    """Keep Markdown table rows intact while rendering line breaks inside cells."""
    lines=source.split('\n')
    separator=r'\s*\|?\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)*\|?\s*'
    for index in range(1,len(lines)):
        if '|' not in lines[index] or '|' not in lines[index-1] or not re.fullmatch(separator,lines[index]):
            continue
        row=index-1
        while row<len(lines) and lines[row].strip() and '|' in lines[row]:
            parts=re.split(r'(`+[^\x60]*`+)',lines[row])
            for part in range(0,len(parts),2):
                parts[part]=re.sub(r'<br\s*/?>','\u2028',parts[part],flags=re.I)
            lines[row]=''.join(parts)
            row+=1
    return '\n'.join(lines)


def render_markdown(view,text):
    from table_merging import extract_spans,restore_spans
    from inline_comments import split_comments
    text=split_comments(text)[0]
    text,spans=extract_spans(text)
    if not hasattr(view,'scroll_sync'):
        from editor_scroll import ScrollRangeSync
        view.scroll_sync=ScrollRangeSync(view)
    spacing_source=text
    from markdown_links import normalize_pasted_links,apply_accents
    from highlights import prepare_highlights
    from footnotes import prepare,decorate
    text=prepare_highlights(prepare(normalize_pasted_links(literal_list_markers(text))))
    document=view.document();document.clear()
    if not text:return
    cursor=QTextCursor(document);lines=text.split('\n');index=0;has_content=False
    while index<len(lines):
        if not lines[index].strip():
            start=index
            while index<len(lines) and not lines[index].strip():index+=1
            count=index-start
            breaks=count+(1 if has_content and index<len(lines) else 0)
            if not has_content and index==len(lines):breaks=max(0,count-1)
            for _ in range(breaks):cursor.insertBlock(QTextBlockFormat(),QTextCharFormat())
            continue
        if re.fullmatch(r' {0,3}(?:(?:_ *){3,}|(?:- *){3,}|(?:\* *){3,})',lines[index]):
            fmt=QTextBlockFormat();fmt.setProperty(QTextFormat.Property.BlockTrailingHorizontalRulerWidth,QTextLength(QTextLength.Type.PercentageLength,100))
            if cursor.block().text():cursor.insertBlock(QTextBlockFormat(),QTextCharFormat())
            cursor.setBlockFormat(fmt);has_content=True;index+=1
            continue
        block=[];fenced=False
        while index<len(lines):
            line=lines[index]
            if not fenced and (not line.strip() or (block and re.fullmatch(r' {0,3}(?:(?:_ *){3,}|(?:- *){3,}|(?:\* *){3,})',line))):break
            if re.match(r'^\s*(```|~~~)',line):fenced=not fenced;block.append(line)
            else:block.append(line if fenced else line+'  ')
            index+=1
        if cursor.blockFormat().hasProperty(QTextFormat.Property.BlockTrailingHorizontalRulerWidth):cursor.insertBlock(QTextBlockFormat(),QTextCharFormat())
        fragment=QTextDocument();fragment.setBaseUrl(document.baseUrl())
        fragment.setDefaultStyleSheet('p { margin:0; }')
        fragment.setMarkdown(prepare_table_breaks('\n'.join(block)) if not fenced and not block[0].lstrip().startswith(('```','~~~')) else '\n'.join(block))
        first=cursor.block();first_format=fragment.firstBlock().blockFormat()
        cursor.insertFragment(QTextDocumentFragment(fragment))
        if first.isValid():QTextCursor(first).setBlockFormat(first_format)
        has_content=True
    restore_spans(document_tables(document),spans)
    from note_images import decorate_images
    decorate_images(document)
    normalize_tables(document)
    from table_spacing import mark_spacers
    mark_spacers(document,spacing_source,document_tables(document))
    decorate(document)
    view._footnote_returns={}
    view.setTextCursor(QTextCursor(document))
    apply_spacing(view)
    apply_accents(view)


def apply_spacing(view,block=None):
    """Presentation only: 15% more line space, 30% more paragraph space."""
    document=view.document();modified=document.isModified();blocked=view.blockSignals(True)
    try:
        current=block if block is not None else document.firstBlock()
        while current.isValid():
            fmt=current.blockFormat()
            from table_spacing import TABLE_SPACER,ordinary_empty
            if fmt.property(TABLE_SPACER) and ordinary_empty(current):
                fmt.setLineHeight(1,QTextBlockFormat.LineHeightTypes.FixedHeight.value);fmt.setTopMargin(0);fmt.setBottomMargin(0)
                QTextCursor(current).setBlockFormat(fmt)
                if block is not None:break
                current=current.next();continue
            if fmt.property(TABLE_SPACER):fmt.clearProperty(TABLE_SPACER)
            if fmt.lineHeight()!=115 or fmt.bottomMargin()!=10.4:
                fmt.setLineHeight(115,QTextBlockFormat.LineHeightTypes.ProportionalHeight.value)
                fmt.setBottomMargin(10.4)
                QTextCursor(current).setBlockFormat(fmt)
            if block is not None:break
            current=current.next()
    finally:
        document.setModified(modified);view.blockSignals(blocked)
