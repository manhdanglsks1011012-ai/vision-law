"""Relations whose endpoints can themselves be relations; never fake A→C edges."""
import uuid,math
from pathlib import Path

def note_endpoint(note,port):return {'kind':'note','note':note,'port':port}
def edge_endpoint(pair):return {'kind':'edge','edge':list(pair)}
def branch_endpoint(identity):return {'kind':'branch','id':identity}
def validate(board,path):
    links=board.get('branch_links',[])
    if not isinstance(links,list):raise ValueError('Nhánh liên kết không hợp lệ')
    edge_set={tuple(edge) for edge in board['edges']}
    ids=set()
    for link in links:
        if not isinstance(link,dict) or not isinstance(link.get('id'),str) or not link['id'] or link['id'] in ids:raise ValueError('Định danh nhánh không hợp lệ')
        ids.add(link['id'])
    def endpoint(e):
        if not isinstance(e,dict):raise ValueError('Đầu nhánh không hợp lệ')
        if e.get('kind')=='note':
            path(e.get('note'))
            if e['note'] not in board['positions'] or e.get('port') not in ('left','right','top','bottom'):raise ValueError('Cổng ghi chú không hợp lệ')
        elif e.get('kind')=='edge':
            pair=e.get('edge')
            if not isinstance(pair,list) or len(pair)!=2 or tuple(pair) not in edge_set:raise ValueError('Đường gốc không tồn tại')
            for name in pair:path(name)
        elif e.get('kind')=='branch':
            if e.get('id') not in ids:raise ValueError('Nhánh gốc không tồn tại')
        else:raise ValueError('Loại đầu nhánh không hợp lệ')
    try:
        for link in links:
            endpoint(link.get('source'));endpoint(link.get('target'))
            gap=link.get('route_gap',64)
            if not isinstance(gap,(int,float)) or isinstance(gap,bool) or not math.isfinite(gap) or not 16<=gap<=10000:raise ValueError('Khoảng vòng nhánh không hợp lệ')
            if link['source']==link['target']:raise ValueError('Nhánh không thể nối vào chính nó')
            if not isinstance(link.get('categories',[]),list) or not all(isinstance(c,str) for c in link.get('categories',[])):raise ValueError('Phân loại nhánh không hợp lệ')
        if len(ordered_links(board))!=len(links):raise ValueError('Nhánh tham chiếu vòng lặp')
    except (AssertionError,KeyError,TypeError):raise ValueError('Nhánh tham chiếu đầu nối không tồn tại')

def ordered_links(board):
    from collections import deque
    links=board.get('branch_links',[]);lookup={link['id']:link for link in links};counts={};children={}
    for link in links:
        dependencies={e['id'] for e in (link['source'],link['target']) if e['kind']=='branch'};counts[link['id']]=len(dependencies)
        for identity in dependencies:children.setdefault(identity,[]).append(link['id'])
    queue=deque(identity for identity,count in counts.items() if not count);result=[]
    while queue:
        identity=queue.popleft();result.append(lookup[identity])
        for child in children.get(identity,[]):
            counts[child]-=1
            if not counts[child]:queue.append(child)
    return result

def prune(board):
    from collections import deque
    links=board.get('branch_links',[]);ids={link['id'] for link in links};edges={tuple(edge) for edge in board['edges']};children={};removed=set();queue=deque()
    for link in links:
        valid=True
        for e in (link['source'],link['target']):
            if e['kind']=='branch':
                children.setdefault(e['id'],[]).append(link['id']);valid=valid and e['id'] in ids
            elif e['kind']=='note':valid=valid and e['note'] in board['positions']
            else:valid=valid and tuple(e['edge']) in edges
        if not valid:queue.append(link['id'])
    while queue:
        identity=queue.popleft()
        if identity in removed:continue
        removed.add(identity);queue.extend(children.get(identity,[]))
    if 'branch_links' in board:board['branch_links']=[link for link in links if link['id'] not in removed]

def endpoint_notes(board,e,seen=None):
    lookup={link['id']:link for link in board.get('branch_links',[])};seen=set(seen or ());notes=set();pending=[e]
    while pending:
        endpoint=pending.pop()
        if endpoint['kind']=='note':notes.add(endpoint['note'])
        elif endpoint['kind']=='edge':notes.update(endpoint['edge'])
        elif endpoint['id'] not in seen:
            seen.add(endpoint['id']);link=lookup.get(endpoint['id'])
            if link:pending.extend((link['source'],link['target']))
    return notes

def describe(board,e):
    if e['kind']=='note':return Path(e['note']).stem
    if e['kind']=='edge':return 'đường '+ ' → '.join(Path(n).stem for n in e['edge'])
    return 'nhánh '+e['id'][:8]

def contributions(board):
    categories={c['id']:c['name'] for c in board.get('relation_categories',[])}
    leaves={}
    def notes(endpoint):
        if endpoint['kind']=='note':return {endpoint['note']}
        if endpoint['kind']=='edge':return set(endpoint['edge'])
        return leaves.get(endpoint['id'],set())
    for link in ordered_links(board):leaves[link['id']]=notes(link['source'])|notes(link['target'])
    for link in board.get('branch_links',[]):
        note_endpoints=[e for e in (link['source'],link['target']) if e['kind']=='note']
        sources={e['note'] for e in note_endpoints} or notes(link['source'])
        targets=notes(link['source'])|notes(link['target'])
        context={'name':board['name'],'categories':[categories[c] for c in link.get('categories',[]) if c in categories],
                 'note':'Nhánh: '+describe(board,link['source'])+' → '+describe(board,link['target'])+(' · '+link['note'] if link.get('note') else '')}
        for source in sources:
            for target in targets-{source}:yield source,target,board['id']+':branch:'+link['id'],context
