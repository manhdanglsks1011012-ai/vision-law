"""Coordinate file renames with all live documents, boards and undo snapshots."""
from pathlib import Path
from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import QApplication
from PyQt6 import sip
from card_visuals import META,details
from portable_refs import strip_references
from storage import rewrite_note_links,remap_board_paths,relocation_mapper

def relocate(window,source,destination,extra_document=None):
    return relocate_many(window, [(source, destination)], extra_document)


def relocate_many(window, moves, extra_document=None):
    vault = window.vault
    moves = [(source, destination) for source, destination in moves if source != destination]
    if not moves:
        return True
    paths = [(vault.folder_path(source), vault.folder_path(destination)) for source, destination in moves]
    for src, dest in paths:
        if dest.exists():raise FileExistsError('Tên này đã tồn tại trong thư mục. Ghi chú hiện có không bị ghi đè.')
        if not dest.parent.is_dir():raise ValueError('Thư mục đích không tồn tại')
    old_notes = vault.notes()
    mapped = relocation_mapper([(str(src.relative_to(vault.root)), str(dest.relative_to(vault.root)))
                                for src, dest in paths])
    from explorer_state import ExplorerState
    sidebar=ExplorerState(window)
    documents=list(window.documents.values())
    if extra_document is not None and extra_document not in documents:documents.append(extra_document)
    previous=getattr(window,'_relocating',False);window._relocating=True
    src, dest = paths[0]
    incremental=len(paths)==1 and src.is_file() and src.suffix=='.md' and src.parent==dest.parent
    updates=window.updatesEnabled();focus=QApplication.focusWidget()
    if not incremental:window.setUpdatesEnabled(False)
    # Rename/save refreshes are not page transitions.
    desk=getattr(window,'desk',None)
    if desk:desk.motion.animation.stop();desk.motion.clear_motion();desk._motion_depth+=1
    try:
        original_core = extra_document.original_core if extra_document is not None else None
        pending_titles = {
            doc: (doc.title_field.text(), doc.autosave_timer.isActive())
            for doc in documents
            if doc.title_field.text() != doc.card_title and Path(mapped(doc.name)).stem == Path(doc.name).stem
        }
        for doc in documents:
            # The file move updates the stored title together with the filename.
            if not doc._save_content():return False
        if not window.save_layout():return False
        # Vault.relocate validates revisions and rolls back a failed multi-file move.
        window.board.history.commit()
        if len(moves) == 1:
            # Saving edited content already backed up the pre-rename note.
            preserve_backup = extra_document is not None and extra_document.original_core != original_core
            vault.relocate(*moves[0], preserve_backup=preserve_backup)
        else:
            vault.relocate_paths(moves)
        history=window.board.history;history.tim.stop();history.key=None
        for key,(states,index) in history.entries.items():
            if key[0]==str(vault.root):
                for state in states:remap_board_paths(state['data'],mapped)
        for doc in documents:
            old_name=doc.name;new_name=mapped(old_name);cursor=doc.input.textCursor();position=cursor.position();anchor=cursor.anchor()
            states=[rewrite_note_links(vault,value,old_name,old_notes,mapped) for value in getattr(doc.input,'_states',[])]
            state_index=getattr(doc.input,'_state_index',0)
            text,revision=vault.read(new_name);core=strip_references(text);body=META.sub('',core)
            title,summary=details(text,new_name)
            prefix=getattr(doc,'body_heading_prefix','')
            if prefix:
                import re
                match=re.match(r'^# +[^\n]+\n(?:\n)?',body)
                prefix=match[0] if match else '';body=body[len(prefix):]
                doc.body_heading_prefix=prefix
            from note_images import set_context
            set_context(doc.input,vault.root,new_name);set_context(doc.preview,vault.root,new_name)
            doc.name=new_name;doc.revision=revision;doc.original_core=core;doc.metadata=''.join(m[0] for m in META.finditer(core))
            draft_title, resume_autosave = pending_titles.get(doc, (title, False))
            for field,value in ((doc.title_field,draft_title),(doc.summary_field,summary)):
                blocked=field.blockSignals(True)
                if field.text()!=value:field.setText(value)
                field.blockSignals(blocked)
            doc.card_title,doc.card_summary=title,summary
            if doc.input.toPlainText()!=body:
                blocked=doc.input.blockSignals(True);doc.input.setPlainText(body);doc.input.blockSignals(blocked)
                if states and states[min(state_index,len(states)-1)]==body:
                    doc.input._states=states;doc.input._state_index=min(state_index,len(states)-1);doc.input._views=[None]*len(states)
                limit=doc.input.document().characterCount()-1;c=QTextCursor(doc.input.document())
                c.setPosition(min(anchor,limit));c.setPosition(min(position,limit),QTextCursor.MoveMode.KeepAnchor);doc.input.setTextCursor(c)
            doc.saved_source=body
            if hasattr(doc,'previous_source'):doc.previous_source=body
            doc.input.document().setModified(False);doc.autosave_timer.stop();doc.message.setText('Đã lưu')
            if draft_title != title:
                doc.message.setText('Đã lưu nội dung · tên đang chờ cập nhật')
                if resume_autosave:doc.autosave_timer.start()
            doc.heading_label.setText(title)
            if hasattr(doc,'path_label'):doc.path_label.setText('GHI CHÚ / '+new_name)
            doc.setWindowTitle('Lược đồ · '+title+' — Vision law');doc.queue_render()
        window.documents={doc.name:doc for doc in window.documents.values()}
        window.document_order=[mapped(name) for name in window.document_order]
        if window.current_document:window.current_document=mapped(window.current_document)
        expanded=window.vault_pref('expanded',[]);window.set_vault_pref('expanded',[mapped(name) for name in expanded])
        scopes = window.vault_pref('search_folders', [])
        if scopes:
            window.set_vault_pref('search_folders', [mapped(path) for path in scopes])
        open_filters = window.vault_pref('note_open_filters', {})
        open_folder = open_filters.get('folder')
        if open_folder and mapped(open_folder)!=open_folder:
            window.set_vault_pref('note_open_filters', {**open_filters,'folder':mapped(open_folder)})
        folder=window.vault_pref('new_folder','')
        if folder and folder!='@selected':window.set_vault_pref('new_folder',mapped(folder))
        if incremental:refresh_renamed_note(window,mapped)
        else:window.load(vault.root,preserve_documents=True,skip_save=True)
        for group in window.desk.groups:group.update_title()
        if not incremental:
            for doc in window.documents.values():doc.refresh_relations()
        from note_picker import NotePicker
        for picker in window.findChildren(NotePicker):picker.refresh_names(mapped)
        from note_open_picker import NoteOpenPicker
        for picker in window.findChildren(NoteOpenPicker):picker.refresh_names(mapped)
        switcher=window.page_switcher
        if switcher.popup:
            from PyQt6.QtGui import QIcon
            for i,group in enumerate(switcher.choices):
                if group is not None:
                    switcher.list.item(i).setText(group.sub.windowTitle());switcher.list.item(i).setIcon(QIcon(group.grab()))
        window.statusBar().showMessage('Đã đổi tên và cập nhật tệp, tab, thẻ, bảng và các dẫn chiếu')
        return True
    finally:
        # Incremental renames do not call Window.load(), so they must resume
        # history themselves after remapping its paths. Otherwise key=None
        # disables every later commit/undo until the next vault reload.
        history=window.board.history
        if history.key is None and window.boards and window.active_board:history.activate()
        window._relocating=previous
        if desk:desk._motion_depth-=1
        if focus is not None and not sip.isdeleted(focus) and focus.isVisible():focus.setFocus()
        if not incremental:window.setUpdatesEnabled(updates)
        sidebar.restore(mapped)


def refresh_renamed_note(window,mapped):
    """Remap existing widgets and caches; a rename is not a vault reload."""
    from PyQt6.QtCore import Qt
    from storage import fingerprint
    board=window.board;board.cancel_connection();board.cancel_edge_click();board.quick_preview.hide();board.show_palette(None)
    board.set_hover_connection(None)
    if board.edge_editor:board.edge_editor.close()
    for data in window.boards.data['boards']:remap_board_paths(data,mapped)
    for identity,relative in window.boards._files.items():
        window.boards._revisions[identity]=fingerprint((window.vault.root/relative).read_text(encoding='utf-8'))
    window.boards._reference_signature=None
    window.names[:]=[mapped(name) for name in window.names]
    for attr in ('_note_details','_note_detail_stamps'):
        setattr(window,attr,{mapped(name):value for name,value in getattr(window,attr,{}).items()})
    index=getattr(window.vault,'reference_index',None)
    if index:
        index.paths={name:window.vault.root/name for name in window.names}
        index.outgoing={mapped(name):{mapped(n) for n in values} for name,values in index.outgoing.items()}
        index.incoming={mapped(name):{mapped(n) for n in values} for name,values in index.incoming.items()}
        index.stamps={mapped(name):value for name,value in index.stamps.items()}
    changed=[];items={};label_paths=set()
    for old,item in window.tree_items.items():
        name=mapped(old)
        if name!=old:
            changed.append(name);label_paths.update((old,name));item.setData(0,Qt.ItemDataRole.UserRole,name);item.setToolTip(0,name)
        items[name]=item
    window.tree_items=items
    window.list.sync_file_labels(label_paths)
    board.cards={mapped(name):card for name,card in board.cards.items()}
    for name,card in board.cards.items():
        if card.name!=name:card.name=name;card.reload_text()
    for pipe in board.edges:pipe.setData(0,tuple(mapped(name) for name in pipe.data(0)))
    window.connections=[tuple(mapped(name) for name in pair) for pair in window.connections]
    board._edge_map={tuple(pipe.data(0)):pipe for pipe in board.edges};board._edge_topology=None
    board.redraw_edges()
    for doc in window.documents.values():
        for row in doc.relationship_cards:
            record=row.reference_record;record['other']=mapped(record['other']);record['pair']=tuple(mapped(n) for n in record['pair'])
        for name in changed:doc.refresh_reference_details(name)
    # Keep rows in place while editing a title; explicit sorting/reload can
    # reorder later without moving the explorer underneath the reader.
