"""Portable Markdown footnotes projected into editable Qt text formats."""
import re
from urllib.parse import quote,unquote
from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QTextFormat,QTextCharFormat,QTextCursor,QTextDocument,QTextDocumentFragment,QColor
REF=int(QTextFormat.Property.UserProperty)+61
MARKER=REF+1
DEFINITION=REF+2
CONTINUATION=REF+3
REFERENCE=re.compile(r'(?<![\\!])\[\^([^\]\s]+)\]')
DEFINE=re.compile(r'^ {0,3}\[\^([^\]\s]+)\]:[ \t]*(.*)$')

def normalize_legacy_footnotes(text):
    """Repair only a matched old escaped reference/definition pair, not literals."""
    escaped=re.compile(r'\\\[\^([^\]\\\s]+)\\\]')
    escaped_definition=re.compile(r'^ {0,3}\\\[\^([^\]\\\s]+)\\\]:')
    definitions={};references=set();raw_definitions=set();fence=None
    def ordinary_parts(line):return re.split(r'(`+[^`]*`+)',line)
    for line in text.split('\n'):
        mark=re.match(r'^\s*(```+|~~~+)',line)
        if mark:
            token=mark[1][0];fence=None if fence==token else token;continue
        if fence or line.startswith(('    ','\t')):continue
        raw=DEFINE.match(line)
        if raw:raw_definitions.add(raw[1])
        definition=escaped_definition.match(line)
        if definition:definitions[definition[1]]=definitions.get(definition[1],0)+1;continue
        for part in ordinary_parts(line):
            if not part.startswith('`'):references.update(escaped.findall(part))
    repair={label for label,count in definitions.items() if count==1 and label in references and label not in raw_definitions}
    if not repair:return text
    result=[];fence=None
    for line in text.split('\n'):
        mark=re.match(r'^\s*(```+|~~~+)',line)
        if mark:
            token=mark[1][0];fence=None if fence==token else token;result.append(line);continue
        if fence or line.startswith(('    ','\t')):result.append(line);continue
        pieces=ordinary_parts(line)
        for i,part in enumerate(pieces):
            if not part.startswith('`'):pieces[i]=escaped.sub(lambda m:'[^'+m[1]+']' if m[1] in repair else m[0],part)
        result.append(''.join(pieces))
    return '\n'.join(result)

def reference_format(label):
    from markdown_links import ACCENT
    fmt=QTextCharFormat();fmt.setProperty(REF,label);fmt.setAnchor(True);fmt.setAnchorHref('vl-footnote:'+quote(label,safe=''));fmt.setForeground(QColor(ACCENT));fmt.setFontUnderline(False);fmt.setVerticalAlignment(QTextCharFormat.VerticalAlignment.AlignSuperScript)
    return fmt

def _references(text):
    pieces=re.split(r'(`+[^`]*`+)',text)
    for i,piece in enumerate(pieces):
        if not piece.startswith('`'):
            pieces[i]=REFERENCE.sub(lambda m:'['+m[1]+'](vl-footnote:'+quote(m[1],safe='')+')',piece)
    return ''.join(pieces)

def prepare(text):
    text=normalize_legacy_footnotes(text)
    result=[];fence=None;definition=None
    for line in text.split('\n'):
        match=re.match(r'^\s*(```+|~~~+)',line)
        if match:
            token=match[1][0];fence=None if fence==token else token;definition=None;result.append(line);continue
        if fence or line.lstrip().startswith('<!--'):result.append(line);continue
        match=DEFINE.match(line)
        if match:
            definition=match[1];result.append('['+definition+' ↩](vl-footnote-back:'+quote(definition,safe='')+') '+_references(match[2]));continue
        if definition and (line.startswith('    ') or line.startswith('\t')):
            body=line[4:] if line.startswith('    ') else line[1:]
            result.append('[↳](vl-footnote-cont:'+quote(definition,safe='')+') '+_references(body));continue
        if line.strip():definition=None
        # Four-space code outside a footnote remains literal.
        result.append(line if line.startswith(('    ','\t')) else _references(line))
    return '\n'.join(result)

def decorate(document):
    """Attach source metadata; no textual marker substitution is needed later."""
    blocks=[];block=document.firstBlock()
    while block.isValid():
        fragments=[];it=block.begin()
        while not it.atEnd():
            fragment=it.fragment();it+=1
            if fragment.isValid():fragments.append((fragment.position(),fragment.length(),fragment.charFormat()))
        blocks.append((block,fragments));block=block.next()
    for block,fragments in blocks:
        for start,length,fmt in fragments:
            href=fmt.anchorHref()
            if href.startswith('vl-footnote:'):
                label=unquote(href.split(':',1)[1]);c=QTextCursor(document);c.setPosition(start);c.setPosition(start+length,QTextCursor.MoveMode.KeepAnchor);c.mergeCharFormat(reference_format(label))
            elif href.startswith(('vl-footnote-back:','vl-footnote-cont:')):
                label=unquote(href.split(':',1)[1]);c=QTextCursor(document);c.setPosition(start);c.setPosition(start+length,QTextCursor.MoveMode.KeepAnchor)
                marker=QTextCharFormat();marker.setProperty(MARKER,label);marker.setFontUnderline(False);c.mergeCharFormat(marker)
                bf=block.blockFormat()
                if href.startswith('vl-footnote-back:'):bf.setProperty(DEFINITION,label)
                elif not bf.property(DEFINITION):bf.setProperty(CONTINUATION,label)
                QTextCursor(block).setBlockFormat(bf)

def fragment(source):
    from highlights import prepare_highlights
    doc=QTextDocument();doc.setMarkdown(prepare_highlights(prepare(source)));decorate(doc)
    from note_images import decorate_images
    decorate_images(doc);return QTextDocumentFragment(doc)

def reference_positions(document,label):
    positions=[];block=document.firstBlock()
    while block.isValid():
        if block.blockFormat().property(int(QTextFormat.Property.UserProperty)+51):
            definition=DEFINE.match(block.text())
            for match in REFERENCE.finditer(block.text()):
                if match[1]==label and not (definition and match.start()<definition.start(2)):
                    positions.append(block.position()+len(block.text()[:match.start()].encode('utf-16-le'))//2)
        else:
            it=block.begin()
            while not it.atEnd():
                f=it.fragment();it+=1
                if f.charFormat().property(REF)==label:positions.append(f.position())
        block=block.next()
    return positions

def navigate(view,url):
    scheme=url.scheme().lower()
    if scheme not in ('vl-footnote','vl-footnote-back','vl-footnote-cont'):return False
    label=unquote(url.toString().split(':',1)[1]);doc=view.document()
    if not hasattr(view,'_footnote_returns'):view._footnote_returns={}
    if scheme=='vl-footnote':
        current=QTextCursor(view.textCursor());positions=reference_positions(doc,label)
        ordinal=min(range(len(positions)),key=lambda i:abs(positions[i]-current.position())) if positions else None
        view._footnote_returns[label]=(current,ordinal)
    else:
        saved=view._footnote_returns.get(label)
        if saved is not None:
            previous,ordinal=saved;positions=reference_positions(doc,label)
            if ordinal is not None and ordinal<len(positions):
                previous=QTextCursor(doc);previous.setPosition(positions[ordinal])
            if not previous.isNull() and previous.document() is doc:
                view.setTextCursor(previous);view.ensureCursorVisible();return True
    block=doc.firstBlock();target=None
    while block.isValid():
        if scheme=='vl-footnote':
            definition=block.blockFormat().property(DEFINITION);raw=DEFINE.match(block.text())
            if definition==label or (raw and raw[1]==label):
                target=QTextCursor(block)
                if raw:target.setPosition(block.position()+len(block.text()[:raw.start(2)].encode('utf-16-le'))//2)
                else:
                    it=block.begin()
                    while not it.atEnd():
                        f=it.fragment();it+=1
                        if f.charFormat().property(MARKER)==label:target.setPosition(min(f.position()+f.length()+1,block.position()+block.length()-1));break
                break
        else:
            it=block.begin()
            while not it.atEnd():
                f=it.fragment();it+=1
                if f.charFormat().property(REF)==label:target=QTextCursor(doc);target.setPosition(f.position());break
            if target is not None:break
            for match in REFERENCE.finditer(block.text()):
                if match[1]==label:target=QTextCursor(block);target.setPosition(block.position()+len(block.text()[:match.start()].encode('utf-16-le'))//2);break
            if target is not None:break
        block=block.next()
    if target is None:return False
    view.setTextCursor(target);view.ensureCursorVisible();return True
