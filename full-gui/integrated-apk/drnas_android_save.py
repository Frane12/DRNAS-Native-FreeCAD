"""Native FreeCAD serialization and Android Save acknowledgement.

The Android provider is handled by Java. No Qt file dialogs or substitute CAD
serialization are used here. Each request retains a complete private FCStd.
"""
import json
import os
from pathlib import Path
import uuid
import zipfile

import FreeCAD as App
import FreeCADGui as Gui
from drnas_android_runtime import _drnas_mark

_sessions = {}
_pending = {}
_watching = False
_revision = 0


class _SaveObserver:
    def changed(self, *_unused):
        # App/Gui observers can be called while FCStd restore is constructing
        # native objects. Their Python proxy may exist before its C++ object or
        # Document property is safe to inspect. Never dereference any callback
        # argument, including getattr(), str(), repr(), Name or Document.
        # A global mutation epoch is conservative: unrelated document changes
        # may retain a dirty flag, but cannot incorrectly clear pending edits.
        global _revision
        _revision += 1

    slotChangedObject = changed
    slotCreatedObject = changed
    slotDeletedObject = changed
    slotChangedDocument = changed
    slotRecomputedDocument = changed
    slotCreatedDocument = changed

    def slotDeletedDocument(self, document):
        self.changed()
        # Identity comparisons on Python references do not touch native proxies.
        # Release closed document references; Gui's distinct document wrapper
        # may also notify, but only the identical App proxy removes its session.
        for name, session in tuple(_sessions.items()):
            if session['document'] is document:
                del _sessions[name]
        for request in _pending.values():
            if request['document'] is document:
                request['document'] = None


_observer = _SaveObserver()


def _filename(document):
    name = Path(document.FileName).name if document.FileName else str(document.Label)
    for suffix in ('.FCBak', '.FCStd'):
        if name.lower().endswith(suffix.lower()):
            name = name[:-len(suffix)]
    name = ''.join('_' if c in '/\\' or ord(c) < 32 else c for c in name).strip(' .')
    name = name.encode('utf-8')[:120].decode('utf-8', errors='ignore')
    return (name or 'Dokument') + '.FCStd'


def prepare_save(directory):
    global _watching
    doc = App.ActiveDocument
    if doc is None:
        raise RuntimeError('Nema aktivnog dokumenta za spremanje')
    document_name = doc.Name
    if not _watching:
        App.addDocumentObserver(_observer)
        Gui.addDocumentObserver(_observer)
        _watching = True
    session = _sessions.get(document_name)
    if session is None or session['document'] is not doc:
        session = {'document': doc, 'key': uuid.uuid4().hex}
        _sessions[document_name] = session
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    filename = _filename(doc)
    target = directory / filename
    token = uuid.uuid4().hex
    gui = Gui.getDocument(document_name)
    modified = bool(gui.Modified)
    revision = _revision
    parameters = App.ParamGet('User parameter:BaseApp/Preferences/Mod/Part/General')
    previous = parameters.GetBool('DirectAccess', True)
    document_parameters = App.ParamGet('User parameter:BaseApp/Preferences/Document')
    previous_thumbnail = document_parameters.GetBool('SaveThumbnail', True)
    _drnas_mark('ANDROID_SAVE SERIALIZE_BEGIN document=' + document_name
                + ' DirectAccess=False SaveThumbnail=False')
    try:
        parameters.SetBool('DirectAccess', False)
        # Gui::Document::Save normally queues Thumbnail::SaveDocFile, which
        # calls renderToImage with a separate offscreen GL path. It is optional
        # FCStd preview data; avoid that unvalidated GPU path on Android.
        document_parameters.SetBool('SaveThumbnail', False)
        doc.saveCopy(str(target))
        # saveCopy's Python wrapper returns None even if native saveCopy returns
        # false. Verify the actual payload before Android can truncate a target.
        with zipfile.ZipFile(target) as archive:
            if 'Document.xml' not in archive.namelist() or archive.testzip() is not None:
                raise ValueError('Spremljena FCStd arhiva nije ispravna')
        with target.open('rb') as stream:
            os.fsync(stream.fileno())
    finally:
        parameters.SetBool('DirectAccess', previous)
        document_parameters.SetBool('SaveThumbnail', previous_thumbnail)
        # Serializing a private copy must never announce an external save.
        gui.Modified = modified or _revision != revision
    metadata = {'token': token, 'key': session['key'], 'document': document_name,
                'path': str(target), 'filename': filename, 'bytes': target.stat().st_size}
    temporary = directory / 'snapshot.json.tmp'
    with temporary.open('w', encoding='utf-8') as stream:
        json.dump(metadata, stream, ensure_ascii=False)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, directory / 'snapshot.json')
    _pending[token] = {'document': doc, 'document_name': document_name, 'revision': revision}
    _drnas_mark('ANDROID_SAVE SERIALIZE_OK bytes=' + str(metadata['bytes']))
    return metadata


def finish_save(token, successful, mark_clean=True):
    request = _pending.pop(token, None)
    if request is None:
        return False
    if not successful:
        _drnas_mark('ANDROID_SAVE NOT_COMMITTED local_copy_retained=1')
        return False
    doc = request['document']
    document_name = request['document_name']
    try:
        # Never inspect the original proxy after a potentially asynchronous
        # close/restore. Look up by the already-captured Python name string.
        same_document = doc is not None and App.getDocument(document_name) is doc
    except Exception:
        same_document = False
    # Never clear edits made while the provider was writing, or a newly opened
    # document that happens to reuse the original document's name.
    clean = (mark_clean and same_document and
             _revision == request['revision'])
    if clean:
        Gui.getDocument(document_name).Modified = False
    _drnas_mark('ANDROID_SAVE COMMITTED clean=' + str(bool(clean)))
    return bool(clean)
