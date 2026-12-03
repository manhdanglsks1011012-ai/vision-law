"""Cell spans stored alongside readable Markdown tables, without duplicate text."""
import json
import re
from PyQt6.QtGui import QTextDocument,QTextDocumentFragment,QTextCursor

SPANS=re.compile(r'\n?<!-- vision-law-table-spans: (.*?) -->\n?')

def extract_spans(text):
    match=SPANS.search(text)
    try:spans=json.loads(match[1]) if match else []
    except (ValueError,TypeError):spans=[]
    return SPANS.sub('',text),spans if isinstance(spans,list) else []

def restore_spans(tables,metadata):
    for table,entry in zip(tables,metadata):
        spans=entry.get("cells",[]) if isinstance(entry,dict) else []
        if not isinstance(spans,list):continue
        occupied=set()
        for span in spans:
            if not isinstance(span,dict):continue
            values=[span.get(key) for key in ('row','column','rows','columns')]
            if any(type(v) is not int for v in values):continue
            row,col,rows,cols=values
            if min(row,col)<0 or min(rows,cols)<1 or rows*cols<=1 or row+rows>table.rows() or col+cols>table.columns():continue
            cells={(r,c) for r in range(row,row+rows) for c in range(col,col+cols)}
            if occupied.intersection(cells):continue
            table.mergeCells(row,col,rows,cols);occupied.update(cells)
            content=span.get('content')
            if isinstance(content,str):
                cell=table.cellAt(row,col);cursor=cell.firstCursorPosition()
                cursor.setPosition(cell.lastCursorPosition().position(),QTextCursor.MoveMode.KeepAnchor)
                fragment=QTextDocument();fragment.setBaseUrl(table.document().baseUrl());fragment.setMarkdown(content)
                cursor.insertFragment(QTextDocumentFragment(fragment))

def selected_rectangle(cursor):
    if not cursor.hasComplexSelection():return None
    row,rows,col,cols=cursor.selectedTableCells()
    if rows*cols<2:return None
    table=cursor.currentTable()
    for r in range(row,row+rows):
        for c in range(col,col+cols):
            cell=table.cellAt(r,c)
            if cell.row()<row or cell.column()<col or cell.row()+cell.rowSpan()>row+rows or cell.column()+cell.columnSpan()>col+cols:return None
    return row,col,rows,cols
