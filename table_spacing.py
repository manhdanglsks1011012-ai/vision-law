"""Keep Markdown table separators distinct from editable blank paragraphs."""
import re
from PyQt6.QtGui import QTextCursor,QTextFormat

TABLE_SPACER=QTextFormat.Property.UserProperty.value+303


def ordinary_empty(block):
    fmt=block.blockFormat()
    return (not block.text().strip() and not QTextCursor(block).currentTable() and not block.textList()
            and not fmt.hasProperty(QTextFormat.Property.BlockTrailingHorizontalRulerWidth)
            and fmt.property(QTextFormat.Property.BlockCodeLanguage) is None)


def source_gaps(source):
    lines=source.split('\n');result=[];fence=None;i=0
    while i<len(lines):
        line=lines[i];mark=re.match(r'^\s*(`{3,}|~{3,})',line)
        if mark:
            token=mark[1][0];fence=None if fence==token else token;i+=1;continue
        cells=line.strip().strip('|').split('|')
        separator='|' in line and all(re.fullmatch(r'\s*:?-{3,}:?\s*',cell) for cell in cells)
        if not fence and separator and i and '|' in lines[i-1] and lines[i-1].strip():
            start=i-1;end=i+1
            while end<len(lines) and lines[end].strip() and '|' in lines[end]:end+=1
            before=start
            while before and not lines[before-1].strip():before-=1
            after=end
            while after<len(lines) and not lines[after].strip():after+=1
            # One empty Markdown line separates the table from nearby prose;
            # it is syntax, not an editable visual blank paragraph.
            result.append((max(0,start-before-(1 if before else 0)),max(0,after-end-1)))
            i=end;continue
        i+=1
    return result


def mark_spacers(document,source,tables):
    gaps=source_gaps(source)
    if len(gaps)!=len(tables):return
    states={}
    for table,(before,after) in zip(tables,gaps):
        for count,block,direction in ((before,document.findBlock(table.firstPosition()).previous(),-1),(after,document.findBlock(table.lastPosition()).next(),1)):
            blocks=[]
            while block.isValid() and ordinary_empty(block):
                blocks.append(block);block=block.previous() if direction<0 else block.next()
            if direction<0:blocks.reverse()
            for i,block in enumerate(blocks):
                position=block.position();visible=i<count
                old=states.get(position);states[position]=(block,visible or (old[1] if old else False))
    for block,visible in states.values():
        fmt=block.blockFormat();fmt.setProperty(TABLE_SPACER,not visible);QTextCursor(block).setBlockFormat(fmt)


def near_table(block):
    for direction in (-1,1):
        other=block.previous() if direction<0 else block.next()
        while other.isValid():
            if QTextCursor(other).currentTable():return True
            if not ordinary_empty(other):break
            other=other.previous() if direction<0 else other.next()
    return False
