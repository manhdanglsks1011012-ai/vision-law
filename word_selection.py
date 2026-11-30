"""Expand mouse selections to Unicode word edges, retaining drag direction."""
import unicodedata
from PyQt6.QtGui import QTextCursor


def word_character(character):
    return bool(character) and (character.isalnum() or character=='_' or unicodedata.category(character).startswith('M'))


def select_words(view,anchor,position):
    if anchor==position or view.textCursor().hasComplexSelection():return
    document=view.document();start,end=sorted((anchor,position));limit=document.characterCount()-1
    start=max(0,min(start,limit));end=max(0,min(end,limit))
    if start<limit and word_character(document.characterAt(start)):
        word=QTextCursor(document);word.setPosition(start);word.select(QTextCursor.SelectionType.WordUnderCursor);start=word.selectionStart()
    if end>0 and end<limit and word_character(document.characterAt(end-1)) and word_character(document.characterAt(end)):
        word=QTextCursor(document);word.setPosition(end);word.select(QTextCursor.SelectionType.WordUnderCursor);end=word.selectionEnd()
    cursor=QTextCursor(document);cursor.setPosition(start if position>=anchor else end)
    cursor.setPosition(end if position>=anchor else start,QTextCursor.MoveMode.KeepAnchor)
    view.setTextCursor(cursor)
