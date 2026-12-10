"""Exercise Agent disclosure buttons through the main window with an isolated profile."""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
profile = tempfile.TemporaryDirectory(prefix="umeko-agent-accordion-")
os.environ.update(UMEKO_DATA_DIR=profile.name, PI_CODING_AGENT_DIR=profile.name + "/pi")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QAccessible
from PySide6.QtTest import QTest
from main import create_application
import shiboken6

app, engine, backend = create_application()
window = engine.rootObjects()[0]
out = ROOT / "artifacts/screenshots"
out.mkdir(parents=True, exist_ok=True)
warnings = []
engine.warnings.connect(lambda errors: warnings.extend(error.toString() for error in errors))


def item(name):
    stack = [window.contentItem()]
    while stack:
        obj = stack.pop()
        if obj.objectName() == name:
            return obj
        stack.extend(obj.childItems())
    raise AssertionError(name)


def click(name):
    obj = item(name)
    assert obj.isVisible(), name
    QTest.mouseClick(window, Qt.LeftButton, Qt.NoModifier, obj.mapToScene(obj.boundingRect().center()).toPoint())
    QTest.qWait(150)


def reveal(obj):
    flick = item("settingsScroll").property("contentItem")
    QTest.qWait(150)
    y = obj.mapToItem(flick, QPointF()).y() + flick.property("contentY")
    flick.setProperty("contentY", max(0, min(y - 8, flick.property("contentHeight") - flick.height())))
    QTest.qWait(100)


def capture(label):
    QTest.qWait(200)
    assert window.grabWindow().save(str(out / ("agent-accordion-" + label + ".png")))


try:
    window.resize(1080, 760)
    window.requestActivate()
    backend.setLanguage("en")
    QTest.qWait(300)
    click("settingsButton")
    click("settingsTab_3")
    pi, widgets, desktop = [item(name) for name in (
        "openPiSettingsButton", "openDesktopPluginsButton", "openUmekoDesktopSettingsButton")]
    assert all(not header.property("expanded") for header in (pi, widgets, desktop))
    capture("initial")
    search = item("piSettingsSearch")
    search.forceActiveFocus()
    QTest.keyClick(window, Qt.Key_Tab)
    assert pi.hasActiveFocus()
    QTest.keyClick(window, Qt.Key_Return)
    assert pi.property("expanded")
    state = QAccessible.queryAccessibleInterface(pi).state()
    assert state.checkable and state.checked
    QTest.keyClick(window, Qt.Key_Space)
    assert not pi.property("expanded")
    QTest.keyClick(window, Qt.Key_Tab)
    assert widgets.hasActiveFocus()
    QTest.keyClick(window, Qt.Key_Space)
    assert item("desktopPluginsPage").isVisible()
    reveal(desktop)
    click(desktop.objectName())
    assert desktop.property("expanded") and widgets.property("expanded")
    capture("expanded")
    reveal(search)
    backend.setLanguage("zh")
    search.setProperty("text", "自定义指令")
    QTest.qWait(100)
    editor = item("agentInstructions")
    assert editor.isVisible() and pi.property("expanded") and widgets.property("expanded")
    editor.setProperty("text", "Agent settings acceptance fixture")
    reveal(editor)
    capture("search")
    search.clear()
    QTest.qWait(100)
    assert not pi.property("expanded") and desktop.property("expanded") and widgets.property("expanded")
    search.setProperty("text", "自定义指令")
    assert editor.property("text") == "Agent settings acceptance fixture"
    save = item("saveAgentButton")
    reveal(save)
    click(save.objectName())
    assert backend.config["agent"]["instructions"] == "Agent settings acceptance fixture", (window.property("notification"), save.mapToScene(save.boundingRect().center()), editor.property("text"))
    search.clear()
    reveal(widgets)
    click(widgets.objectName())
    reveal(desktop)
    click(desktop.objectName())
    backend.setTheme("dark")
    window.resize(860, 680)
    QTest.qWait(150)
    reveal(pi)
    for header in (pi, widgets, desktop):
        rect = header.mapRectToScene(header.boundingRect())
        assert rect.left() >= 0 and rect.right() <= window.width() + 1
    capture("narrow-dark")
    assert not warnings, warnings
    print("AGENT_ACCORDION_OK: main-window navigation, keyboard, accessibility, independent groups, search, draft, save, narrow dark layout")
finally:
    backend.close()
    shiboken6.delete(engine)
