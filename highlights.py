"""Obsidian highlight markers for every Markdown rendering path."""
import re

COLOR = '#665522'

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
            parts[index]=re.sub(r'(?<!\\)==(?=\S)(.+?)(?<=\S)(?<!\\)==',lambda m:'<span style="background-color:'+COLOR+'">'+m[1]+'</span>',parts[index])
        lines.append(''.join(parts))
    return '\n'.join(lines)
