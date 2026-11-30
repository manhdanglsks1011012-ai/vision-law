"""Semantic categories belong to a directed relation, independent of its origin."""
from copy import deepcopy
NEUTRAL_COLOR='#a29aa9'
DEFAULT_CATEGORIES=[
 {'id':'next','name':'Đi tiếp','color':'#86bc83'},
 {'id':'explanation','name':'Giải thích','color':'#b69af3'},
 {'id':'example','name':'Ví dụ minh họa','color':'#6aabf5'},
 {'id':'counterargument','name':'Phản biện','color':'#f06464'},
 {'id':'exception','name':'Ngoại lệ','color':'#e58abb'},
 {'id':'question','name':'Câu hỏi','color':'#e4c768'}]

def ensure_category_colors(board):
    if board.get('relation_color_version',0)>=2:return
    colors={c['name'].casefold():c['color'] for c in DEFAULT_CATEGORIES}
    for category in board['relation_categories']:
        name=category['name'].strip().casefold()
        if name in colors:category['color']=colors[name]
        else:category.setdefault('color',NEUTRAL_COLOR)
    board['relation_color_version']=2

def ordered_categories(categories):
    return sorted(categories,key=lambda c:0 if c['name'].strip().casefold()=='đi tiếp' else 2 if c['name'].strip().casefold()=='câu hỏi' else 1)

def ensure_categories(board):
    if 'relation_categories' in board:
        categories=board['relation_categories']
        if board.get('relation_defaults_version',0)<1:
            for default in (DEFAULT_CATEGORIES[0],DEFAULT_CATEGORIES[-1]):
                if any(c['name'].strip().casefold()==default['name'].casefold() for c in categories):continue
                category=deepcopy(default);taken={c['id'] for c in categories};index=2
                while category['id'] in taken:category['id']=default['id']+'_'+str(index);index+=1
                categories.append(category)
            board['relation_defaults_version']=1
        categories[:]=ordered_categories(categories)
        ensure_category_colors(board)
        return
    categories=deepcopy(DEFAULT_CATEGORIES);assignments=board.setdefault('edge_categories',{})
    for note,config in board.get('dossiers',{}).items():
        for side,groups in config.items():
            for group in groups:
                category=next((c for c in categories if c['name']==group['name']),None)
                if category is None:
                    category={'id':group['id'],'name':group['name'],'color':group.get('color',NEUTRAL_COLOR)};categories.append(category)
                for other in group.get('members',[]):
                    pair=(note,other) if side=='out' else (other,note)
                    chosen=assignments.setdefault('\n'.join(pair),[])
                    if category['id'] not in chosen:chosen.append(category['id'])
    board['relation_categories']=ordered_categories(categories);board['relation_defaults_version']=1
    ensure_category_colors(board)


def merged_relations(window,note,side,all_boards=False):
    from dossier import legacy_related
    boards=window.boards.data['boards'] if all_boards else [window.boards.get(window.active_board)]
    legacy=legacy_related(window,note,side)
    result=[]
    for board in boards:
        ensure_categories(board)
        records=[]
        for source,target in board['edges']:
            if (side=='out' and source==note) or (side=='in' and target==note):
                style=board.get('edge_styles',{}).get(source+'\n'+target,{})
                records.append({'other':target if side=='out' else source,'pair':(source,target),'label':style.get('label',''),
                                'board':board['name'],'board_id':board['id'],'legacy':False})
        # Legacy references are displayed once in the current board's classification.
        if board['id']==window.active_board:
            pairs={r['pair'] for r in records}
            for item in legacy:
                all_pairs={tuple(edge) for b in boards for edge in b['edges']}
                if item['pair'] not in pairs and (not all_boards or item['pair'] not in all_pairs):
                    records.append({**item,'label':board.get('edge_styles',{}).get('\n'.join(item['pair']),{}).get('label',''),'board':board['name'],'board_id':board['id']})
        for record in records:
            key='\n'.join(record['pair'])
            if key in board.get('hidden_references',[]):continue
            record['categories']=list(board.get('edge_categories',{}).get(key,[]))
            record['category_names']=[c['name'] for c in board['relation_categories'] if c['id'] in record['categories']]
            result.append(record)
    return result


def relation_label(board,pair):
    ensure_categories(board)
    chosen=board.get('edge_categories',{}).get('\n'.join(pair),[])
    names=[c['name'] for c in board['relation_categories'] if c['id'] in chosen]
    return ' · '.join(names) if names else 'Chưa phân loại'
