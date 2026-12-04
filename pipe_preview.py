"""Readable, screen-sized endpoint previews for every pipe shape."""
from html import escape
from pathlib import Path


def endpoint_title(board,endpoint,links,seen=None):
    kind=endpoint.get('kind')
    def title(name):
        card=board.cards.get(name)
        return card.title if card else Path(name).stem
    if kind=='note':return title(endpoint['note'])
    if kind=='edge':return 'Nút rẽ trên ống: '+ ' → '.join(title(n) for n in endpoint['edge'])
    identity=endpoint.get('id');seen=set(seen or ())
    if identity in seen or len(seen)>=4:return 'Nút rẽ trên nhánh liên kết'
    link=links.get(identity)
    if not link:return 'Nút rẽ trên nhánh liên kết'
    seen.add(identity)
    return 'Nút rẽ trên nhánh: '+endpoint_title(board,link['source'],links,seen)+' → '+endpoint_title(board,link['target'],links,seen)


def pipe_preview(board,item):
    if hasattr(item,'branch_id'):
        links=getattr(board.junctions,'_branch_links',{})
        link=links.get(item.branch_id)
        if not link:return escape(item.label)
        source=endpoint_title(board,link['source'],links)
        target=endpoint_title(board,link['target'],links)
    else:
        pair=item.data(0)
        if not pair or len(pair)!=2:return escape(item.label)
        source=endpoint_title(board,{'kind':'note','note':pair[0]}, {})
        target=endpoint_title(board,{'kind':'note','note':pair[1]}, {})
    # Explicit width wraps long legal titles; Qt tooltip stays in screen pixels.
    width=min(420,max(200,board.viewport().width()-40))
    def safe(text):
        # Break opportunities also cover unspaced names without truncating them.
        return escape(str(text)).replace('\n','<br>').replace('/', '/<wbr>')
    return ('<qt><table width="'+str(width)+'" cellspacing="0" cellpadding="4">'
            '<tr><td colspan="2" style="color:#a88bfa;font-size:12px;">'+safe(item.label or 'Chưa phân loại')+'</td></tr>'
            '<tr><td width="38" style="color:#aaa4b2;">Từ</td><td><b>'+safe(source)+'</b></td></tr>'
            '<tr><td style="color:#a88bfa;">↓</td><td style="color:#aaa4b2;font-size:11px;">Chiều liên kết</td></tr>'
            '<tr><td style="color:#aaa4b2;">Đến</td><td><b>'+safe(target)+'</b></td></tr>'
            '</table></qt>')
