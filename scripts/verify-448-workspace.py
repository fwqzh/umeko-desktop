"""Real Qt and SQLite coverage for group chat and its native delivery boundary."""
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Event
from time import monotonic
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))


def run(directory):
    profile = directory / "profile"
    os.environ.update(UMEKO_DATA_DIR=str(profile), PI_CODING_AGENT_DIR=str(profile / "pi"),
                      UMEKO_LANGUAGE="en", QT_QUICK_BACKEND="software")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QCoreApplication, QMimeData, QObject, QPointF, Qt, QUrl
    from PySide6.QtGui import QDragEnterEvent, QDragMoveEvent, QDropEvent, QImage, QInputMethodEvent
    from PySide6.QtQml import QQmlEngine, QQmlExpression
    from PySide6.QtTest import QSignalSpy, QTest
    from app.integration import Completion
    from app.pi_runtime import RELEASE_NAME, verify_runtime
    from app.storage import Store
    from main import create_application

    store = Store(profile)
    store.data.update(selectedProvider="internal", selectedModel="fixture", providers=[{
        "id": "internal", "name": "Local fixture", "api": "internal", "baseUrl": "", "key": "",
        "models": [{"upstream": "fixture", "alias": "fixture"}],
    }])
    store.data["agent"]["agentDir"] = str(profile / "pi")
    store.save()
    settings = profile / "desktop-plugins/settings.json"
    settings.parent.mkdir(exist_ok=True)
    settings.write_text(json.dumps({"config": {"desktop-pet": {"visible": False}}}), encoding="utf-8")
    app, engine, backend = create_application()
    class NoModel:
        ready = True

        def complete(self, *args, **kwargs):
            raise AssertionError("UI fixture must not call a model")

    backend.adapter = backend.gateway.adapter = NoModel()
    window = engine.rootObjects()[0]
    warnings = []
    engine.warnings.connect(lambda values: warnings.extend(value.toString() for value in values))
    window.resize(1320, 950)
    def find(name):
        pending = [window.contentItem()]
        while pending:
            item = pending.pop()
            if item.objectName() == name:
                return item
            if item.objectName() not in ("webSurfaceLoader", "htmlPreviewBrowser"):
                pending.extend(item.childItems())
        return window.findChild(QObject, name)

    def wait(check, label):
        deadline = monotonic() + 8
        while monotonic() < deadline:
            QTest.qWait(20)
            if check():
                return
        raise AssertionError(label + "\n" + "\n".join(warnings))

    def click(name, button=Qt.LeftButton):
        wait(lambda: (item := find(name)) and item.isVisible() and item.isEnabled(), "Unavailable: " + name)
        item = find(name)
        QTest.mouseClick(window, button, Qt.NoModifier, item.mapToScene(item.boundingRect().center()).toPoint())

    def evaluate(name, code):
        item = find(name)
        expression = QQmlExpression(QQmlEngine.contextForObject(item), item, code)
        value, _ = expression.evaluate()
        assert not expression.hasError(), expression.error().toString()
        return value

    def wait_menu(name):
        wait(lambda: find(name).property("opened") and not find(name).property("animating"),
             "Context menu did not open: " + name)

    try:
        click("workspaceGroupChatButton")
        wait(lambda: find("workspaceGroupChat") and find("workspaceGroupChat").isVisible(), "Sidebar route not visible")
        group = backend.sessionGroup
        message = "合成消息 Alpha Bravo Charlie 用于拖选"
        store = group.group_chat_store()
        group.chat.append(store, "user", "all", "Neighbor message")
        row = group.chat.append(store, "user", "all", message)
        wait(lambda: find("groupChatMessages").property("count") == 2, "fixture absent")
        name = "groupChatBubble_" + str(row["id"])
        wait(lambda: (bubble := find(name)) and bubble.isVisible(), "Workspace bubble did not render")
        bubble = find(name)
        stack=[bubble]
        while stack:
            item=stack.pop()
            if item.property("text")==message: break
            stack.extend(item.childItems())
        else: raise AssertionError("no message text")
        from PySide6.QtGui import QFontMetricsF
        fm=QFontMetricsF(item.property("font"))
        def point(prefix): return item.mapToScene(QPointF(fm.horizontalAdvance(prefix)+0.1,item.height()/2)).toPoint()
        start,end=point("合成消息 Alpha "),point("合成消息 Alpha Bravo")
        app.clipboard().setText("fixture-sentinel")
        QTest.mousePress(window, Qt.LeftButton, Qt.NoModifier,start)
        for i in range(1,11): QTest.mouseMove(window,start+(end-start)* (i/10));QTest.qWait(10)
        QTest.mouseRelease(window, Qt.LeftButton, Qt.NoModifier,end)
        QTest.keyClick(window,Qt.Key_C,Qt.ControlModifier);QTest.qWait(100)
        print("selected=",item.property("selectedText"),"clipboard=",app.clipboard().text(),flush=True)
        arm=os.environ["ARM"]
        assert app.platformName() == "windows"
        assert app.clipboard().text()==("Bravo" if arm=="after" else "fixture-sentinel")
        snapshot = Path(os.environ["SHOT_DIR"])
        snapshot.mkdir(parents=True, exist_ok=True)
        assert window.grabWindow().save(str(snapshot / (arm + ".png")))
        click(name,Qt.RightButton);wait_menu("groupChatMessageMenu");click("groupChatCopyMessage")
        assert app.clipboard().text()==message
        click("groupChatComposer")

        for key in "normal draft":
            QTest.keyClick(window, key)
        assert find("groupChatComposer").property("text")=="normal draft"
        print("full copy and composer passed",flush=True)
    finally:
        app.clipboard().clear()
        backend.close()
        window.close()
        app.processEvents()


if __name__ == "__main__":
    with TemporaryDirectory(prefix="umeko-group-chat-") as directory:
        run(Path(directory))
