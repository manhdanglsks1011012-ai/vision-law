"""Keep table structure, but discard rich styling for plain-text paste."""
import csv,io,re
from PyQt6.QtGui import (QTextDocument,QTextCursor,QTextDocumentFragment,QTextCharFormat,QTextBlockFormat,QTextTableFormat,QTextLength)
from reading_view import document_tables,normalize_tables

SEPARATOR=re.compile(r'^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*$',re.MULTILINE)

def table_fragment(mime):
    text=mime.text() if mime.hasText() else '';document=None
    if SEPARATOR.search(text):
        document=QTextDocument();document.setMarkdown('\n'.join(line for line in text.splitlines() if line.strip()))
    elif '\t' in text:
        try:rows=list(csv.reader(io.StringIO(text),delimiter='\t'))
        except csv.Error:rows=[]
        rows=[row for row in rows if row]
        if len(rows)>=2 and len(rows[0])>=2 and sum(bool(cell.strip()) for cell in rows[0])>=2 and all(len(row)==len(rows[0]) for row in rows):
            document=QTextDocument();cursor=QTextCursor(document);table=cursor.insertTable(len(rows),len(rows[0]))
            for r,row in enumerate(rows):
                for c,value in enumerate(row):table.cellAt(r,c).firstCursorPosition().insertText(value)
    if document is None and mime.hasHtml() and re.search(r'<table\b',mime.html(),re.I):
        document=QTextDocument();document.setHtml(mime.html())
    if document is None or not document_tables(document):return None
    # Reset character styles without removing row/column boundaries or empty cells.
    fragments=[];block=document.firstBlock()
    while block.isValid():
        it=block.begin()
        while not it.atEnd():
            fragment=it.fragment();it+=1
            if fragment.isValid():fragments.append((fragment.position(),fragment.length(),fragment.charFormat().isImageFormat()))
        QTextCursor(block).setBlockFormat(QTextBlockFormat());block=block.next()
    for position,length,image in reversed(fragments):
        cursor=QTextCursor(document);cursor.setPosition(position);cursor.setPosition(position+length,QTextCursor.MoveMode.KeepAnchor)
        if image:cursor.removeSelectedText()
        else:cursor.setCharFormat(QTextCharFormat())
    for table in document_tables(document):
        fmt=QTextTableFormat();fmt.setWidth(QTextLength(QTextLength.Type.PercentageLength,100));table.setFormat(fmt)
        for row in range(table.rows()):
            for col in range(table.columns()):
                cell=table.cellAt(row,col);cell_fmt=cell.format();cell_fmt.clearBackground();cell.setFormat(cell_fmt)
    normalize_tables(document)
    return QTextDocumentFragment(document)
