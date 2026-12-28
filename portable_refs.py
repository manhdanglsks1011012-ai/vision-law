"""Managed portable wikilinks with per-board provenance and independent note references."""
import json,re
from pathlib import Path
from storage import atomic_write
START='<!-- vision-law-references:start -->'
END='<!-- vision-law-references:end -->'
BLOCK=re.compile(r'(?:\r?\n){0,2}<!-- vision-law-references:start -->.*?<!-- vision-law-references:end -->(?:\r?\n)?',re.S)
MANIFEST=re.compile(r'<!-- vision-law-references-data: (.*?) -->')
def split_references(text):
    if text.count(START)!=text.count(END) or text.count(START)>1:
        raise ValueError('Phần dẫn chiếu dự phòng không đầy đủ; chưa ghi đè tệp để tránh mất dữ liệu.')
    match=BLOCK.search(text)
    if not match:return text,''
    return text[:match.start()]+text[match.end():],match[0]
def strip_references(text):return split_references(text)[0]
def read_manifest(text):
    match=MANIFEST.search(text)
    if not match:return {}
    try:return json.loads(match[1])
    except (ValueError,TypeError):raise ValueError('Phần dẫn chiếu Vision law bị lỗi; giữ nguyên tệp để phục hồi.')
def clean(value):return ' '.join(str(value).split()).replace('<!--','&lt;!--').replace('-->','--&gt;')
def render(core,entries,existing=None):
    lines=[START,'## Dẫn chiếu','']
    for target,contexts in sorted(entries.items()):
        title=Path(target).stem
        link='[['+target.removesuffix('.md')+']]' if target not in (existing or set()) else '**'+title+'**'
        lines.append('- '+link)
        for context in contexts.values():
            categories=' · '.join(context.get('categories',[])) or 'Chưa phân loại'
            lines.append('  - Danh mục: '+clean(categories)+' | Bảng: '+clean(context['name']))
            if context.get('note'):lines.append('    - Ghi chú: '+clean(context['note']))
    payload=json.dumps(entries,ensure_ascii=False,separators=(',',':')).replace('-->','--\\u003e')
    lines.extend(['','<!-- vision-law-references-data: '+payload+' -->',END])
    return core+'\n\n'+'\n'.join(lines)+'\n'
def sync(vault,data):
    from relation_types import ensure_categories
    contributions={}
    notes=vault.reference_index.names if hasattr(vault,'reference_index') else vault.notes()
    known=set(notes)
    for board in data['boards']:
        ensure_categories(board)
        pairs={tuple(p) for p in board['edges']}

        categories={c['id']:c['name'] for c in board['relation_categories']}
        for pair in pairs:
            if len(pair)!=2:continue
            source,target=pair;key='\n'.join(pair)
            if source not in known or Path(target).suffix.lower()=='.vlaw':continue
            context={'name':board['name'],'categories':[categories[c] for c in board.get('edge_categories',{}).get(key,[]) if c in categories],
                     'note':board.get('edge_styles',{}).get(key,{}).get('label','')}
            contributions.setdefault(source,{ }).setdefault(target,{})[board['id']]=context
        from branch_graph import contributions as branch_contributions
        for source,target,key,context in branch_contributions(board):
            if source in known and Path(target).suffix.lower()!='.vlaw':contributions.setdefault(source,{}).setdefault(target,{})[key]=context
    previous_contributions=getattr(vault,'_portable_contributions',None)
    affected=notes if previous_contributions is None else sorted(source for source in set(contributions)|set(previous_contributions) if contributions.get(source)!=previous_contributions.get(source))
    updates=[]
    for source in affected:
        if source not in known or vault.is_locked(source) or not vault.path(source).exists():continue
        old,revision=vault.read(source);core,_=split_references(old)
        previous=read_manifest(old)
        # Note-created references survive board deletion. Board contributions
        # are reconstructed from current edges, never imported in reverse.
        history={target:{k:v for k,v in contexts.items() if k.startswith('note:')} for target,contexts in previous.items()}
        history={k:v for k,v in history.items() if v}
        for target,contexts in contributions.get(source,{}).items():history.setdefault(target,{}).update(contexts)
        existing=set()
        for target in re.findall(r'(?<!!)\[\[([^\]]+)\]\]',core):
            resolved=vault.resolve(target.split('|')[0].split('#')[0],source,notes)
            if resolved:existing.add(resolved)
        updated=render(core,history,existing) if history else core
        if old!=updated:updates.append((source,old,revision,updated))
    for source,old,revision,updated in updates:
        backup=vault.root/'.vision-law'/'reference-backups'/source
        if not backup.exists():atomic_write(backup,old)
        vault.save(source,updated,revision)
    vault._portable_contributions=contributions
    return [u[0] for u in updates]

def remap(text,mapping):
    if not MANIFEST.search(text):return text
    entries=read_manifest(text)
    updated={}
    for target,contexts in entries.items():updated.setdefault(mapping(target),{}).update(contexts)
    payload=json.dumps(updated,ensure_ascii=False,separators=(',',':')).replace('-->','--\\u003e')
    return MANIFEST.sub(lambda _: '<!-- vision-law-references-data: '+payload+' -->',text)

def note_reference(vault,source,target,categories=(),remove=False):
    old,revision=vault.read(source);core,_=split_references(old);entries=read_manifest(old)
    notes=vault.reference_index.names if hasattr(vault,'reference_index') else vault.notes()
    if remove:
        entries.pop(target,None)
        # Explicit note-level deletion also removes literal source wikilinks,
        # preserving aliases as ordinary visible text.
        pattern=re.compile(r'(?<!!)\[\[([^\]]+)\]\]')
        def drop(match):
            value=match[1];resolved=vault.resolve(value.split('|')[0].split('#')[0],source,notes)
            return (value.split('|',1)[1] if '|' in value else '') if resolved==target else match[0]
        core=pattern.sub(drop,core)
    else:entries.setdefault(target,{})['note:manual']={'name':'Ghi chú','categories':list(categories),'note':''}
    existing={vault.resolve(x.split('|')[0].split('#')[0],source,notes) for x in re.findall(r'(?<!!)\[\[([^\]]+)\]\]',core)}
    text=render(core,entries,existing) if entries else core
    vault.save(source,text,revision)
