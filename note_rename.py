"""Coordinate file renames with all live documents, boards and undo snapshots."""
from pathlib import Path
from PyQt6.QtGui import QTextCursor
from card_visuals import META,details
from portable_refs import strip_references
from storage import rewrite_note_links,remap_board_paths

def relocate(window,source,destination,extra_document=None):
    vault=window.vault
    src=vault.folder_path(source);dest=vault.folder_path(destination)
    if src==dest:return True
    if dest.exists():raise FileExistsError('Tên này đã tồn tại trong thư mục. Hãy chọn tên khác; ghi chú hiện có không bị ghi đè.')
    if not dest.parent.is_dir():raise ValueError('Thư mục đích không tồn tại')
    old_notes=vault.notes()
    def mapped(name):
        path=vault.root/name
        return str((dest/path.relative_to(src)).relative_to(vault.root)) if path.is_relative_to(src) else name
    documents=list(window.documents.values())
    if extra_document is not None and extra_document not in documents:documents.append(extra_document)
    previous=getattr(window,'_relocating',False);window._relocating=True
    try:
        for doc in documents:
            if not doc._save_content():return False
        if not window.save_layout():return False
        # Vault.relocate validates revisions and rolls back a failed multi-file move.
        vault.relocate(source,destination)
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
            doc.name=new_name;doc.revision=revision;doc.original_core=core;doc.metadata=''.join(m[0] for m in META.finditer(core))
            for field,value in ((doc.title_field,title),(doc.summary_field,summary)):
                blocked=field.blockSignals(True);field.setText(value);field.blockSignals(blocked)
            doc.card_title,doc.card_summary=title,summary
            if doc.input.toPlainText()!=body:
                blocked=doc.input.blockSignals(True);doc.input.setPlainText(body);doc.input.blockSignals(blocked)
                if states and states[min(state_index,len(states)-1)]==body:
                    doc.input._states=states;doc.input._state_index=min(state_index,len(states)-1)
                limit=doc.input.document().characterCount()-1;c=QTextCursor(doc.input.document())
                c.setPosition(min(anchor,limit));c.setPosition(min(position,limit),QTextCursor.MoveMode.KeepAnchor);doc.input.setTextCursor(c)
            doc.saved_source=body
            if hasattr(doc,'previous_source'):doc.previous_source=body
            doc.input.document().setModified(False);doc.autosave_timer.stop();doc.message.setText('Đã lưu')
            doc.heading_label.setText(title)
            if hasattr(doc,'path_label'):doc.path_label.setText('GHI CHÚ / '+new_name)
            doc.setWindowTitle('Lược đồ · '+title+' — Vision law');doc.render()
        window.documents={doc.name:doc for doc in window.documents.values()}
        window.document_order=[mapped(name) for name in window.document_order]
        if window.current_document:window.current_document=mapped(window.current_document)
        expanded=window.vault_pref('expanded',[]);window.set_vault_pref('expanded',[mapped(name) for name in expanded])
        folder=window.vault_pref('new_folder','')
        if folder and folder!='@selected':window.set_vault_pref('new_folder',mapped(folder))
        window.load(vault.root,preserve_documents=True,skip_save=True)
        for group in window.desk.groups:group.update_title()
        for doc in window.documents.values():doc.refresh_relations()
        from note_picker import NotePicker
        for picker in window.findChildren(NotePicker):picker.refresh_names(mapped)
        switcher=window.page_switcher
        if switcher.popup:
            from PyQt6.QtGui import QIcon
            for i,group in enumerate(switcher.choices):
                if group is not None:
                    switcher.list.item(i).setText(group.sub.windowTitle());switcher.list.item(i).setIcon(QIcon(group.grab()))
        window.statusBar().showMessage('Đã đổi tên và cập nhật tệp, tab, thẻ, bảng và các dẫn chiếu')
        return True
    finally:window._relocating=previous
