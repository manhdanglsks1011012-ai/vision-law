"""Obsidian highlight markers for every Markdown rendering path."""
import re

COLOR = '#665522'

def highlighted_span(match):
    text=match[1]
    # Qt's Markdown renderer drops Markdown emphasis inside HTML spans.
    # Convert emphasis in the highlighted range before handing it to Qt.
    for marker,opening,closing in (
        ('***','<strong><em>','</em></strong>'),
        ('**','<strong>','</strong>'),
        ('*','<em>','</em>'),
        ('~~','<del>','</del>'),
    ):
        token=re.escape(marker)
        text=re.sub(r'(?<!\\)'+token+r'(?=\S)(.+?)(?<=\S)(?<!\\)'+token,
                    lambda found:opening+found[1]+closing,text)
    return '<span style="background-color:'+COLOR+'">'+text+'</span>'

def prepare_highlights(source):
    lines=[];fence=None
    for line in source.split('\n'):
        mark=re.match(r'^\s*(`{3,}|~{3,})',line)
        if mark:
            token=mark[1][0]
            fence=None if fence==token else token
        if fence or mark or line.startswith(('    ','\t')):
            lines.append(line);continue
        parts=re.split(r'(`+[^`]*`+)',line)
        for index in range(0,len(parts),2):
            # Older notes may contain selected spaces just inside the markers.
            # Match the nearest closing marker even when that selection has spaces.
            parts[index]=re.sub(r'(?<!\\)==((?:\\.|(?!==)[^\\])+)==',highlighted_span,parts[index])
        lines.append(''.join(parts))
    return '\n'.join(lines)
