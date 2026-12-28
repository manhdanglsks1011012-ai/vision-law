"""Shared link presentation and narrowly scoped repair of old rich-paste links."""
import re
from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QColor,QTextCursor,QTextCharFormat,QTextFormat,QDesktopServices
from PyQt6.QtWidgets import QTextEdit
ACCENT='#a88bfa'
RAW=int(QTextFormat.Property.UserProperty)+51
LINK=re.compile(r'(?<!!)\[([^\]\n]+)\]\((https?://[^\s]+?|mailto:[^\s]+?|[^\s()]+\.md(?:#[^\s()]+)?)\)')
# The previous rich-paste path serialized [name](URL) as escaped outer
# brackets containing an autolink. Repair only that exact identical-URL shape.
BROKEN=re.compile(r'\\\[([^\]\n]+)\\\]\(\[(https?://[^\s\]]+)\]\(\2\)\)')
def normalize_pasted_links(text):
    lines=[];fence=None
    for line in text.split('\n'):
        mark=re.match(r'^\s*(```+|~~~+)',line)
        if mark:
            token=mark[1][0];fence=None if fence==token else token;lines.append(line);continue
        if fence:lines.append(line);continue
        parts=re.split(r'(`+[^`]*`+)',line)
        for i,part in enumerate(parts):
            if not part.startswith('`'):parts[i]=BROKEN.sub(lambda m:'['+m[1]+']('+m[2]+')',part)
        lines.append(''.join(parts))
    return '\n'.join(lines)

def apply_accents(view):
    """Use display-only ranges: recoloring must never dirty saved Markdown."""
    from heading_folding import install
    install(view)
    selections=[];block=view.document().firstBlock()
    def add(start,length):
        if length<=0:return
        selected=QTextEdit.ExtraSelection();selected.cursor=QTextCursor(view.document());selected.cursor.setPosition(start);selected.cursor.setPosition(start+length,QTextCursor.MoveMode.KeepAnchor)
        selected.format.setForeground(QColor(ACCENT));selections.append(selected)
    while block.isValid():
        raw=block.blockFormat().property(RAW);it=block.begin()
        while not it.atEnd():
            fragment=it.fragment();it+=1
            if fragment.isValid() and (fragment.charFormat().isAnchor() or fragment.charFormat().fontFixedPitch()):add(fragment.position(),fragment.length())
        if raw:
            text=block.text()
            for match in re.finditer(r'https?://[^\s]+|mailto:[^\s]+|\*\*|__|~~|==|`+|</?u>|^#{1,6}(?= )|\[\^[^\]]+\]|[\[\]()]',text):add(block.position()+len(text[:match.start()].encode('utf-16-le'))//2,len(match[0].encode('utf-16-le'))//2)
        block=block.next()
    if hasattr(view,'inline_comments'):selections.extend(view.inline_comments.accents())
    view.setExtraSelections(selections)

def normalized_url(value):
    value=value.strip()
    if value.startswith('www.'):value='https://'+value
    url=QUrl(value)
    if not value or not url.isValid():raise ValueError('Địa chỉ liên kết không hợp lệ')
    if url.scheme().lower() not in ('http','https','mailto','') or (not url.scheme() and not url.path().lower().endswith('.md')):
        raise ValueError('Dùng URL http/https/mailto hoặc đường dẫn ghi chú .md')
    if url.scheme().lower() in ('http','https') and not url.host():raise ValueError('URL thiếu tên miền')
    return url.toString()

def follow_link(window,source,url,view=None):
    if url.scheme().startswith('vl-footnote'):
        from footnotes import navigate
        return navigate(view,url) if view is not None else False
    if url.scheme().lower() in ('http','https','mailto'):
        from browser_launcher import open_external
        return open_external(url)
    from urllib.parse import unquote
    if url.scheme()=='vision':path=unquote(url.toString()[7:].split('#')[0])
    elif not url.scheme():path=unquote(url.path())
    else:return False
    target=window.vault.resolve(path,source,window.names)
    if target:window.edit(target);return True
    return False
