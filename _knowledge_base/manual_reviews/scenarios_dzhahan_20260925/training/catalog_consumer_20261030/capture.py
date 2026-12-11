"""Render the actual Qt catalog, using recorded exchange OHLC only."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import sys
from common import OUT, ROOT, sha, save
sys.path.insert(0, str(ROOT/'knowledge_bot'))
from pathlib import Path
from PySide6 import QtWidgets, QtGui
from catalog_data import load_catalog_review
from catalog_dialog import CatalogDialog
from desktop_app import OHLCBarItem


def main():
    app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    # Windows offscreen Qt does not enumerate system fonts. Load a real local
    # font for this test artifact; the desktop keeps its native platform font.
    if not QtGui.QFontDatabase.families():
        font=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts/segoeui.ttf'
        font_id=QtGui.QFontDatabase.addApplicationFont(str(font))
        families=QtGui.QFontDatabase.applicationFontFamilies(font_id)
        assert families, 'A font is required for a readable review screenshot'
        app.setFont(QtGui.QFont(families[0],10))
    payload=load_catalog_review(manifest_path=OUT/'display_manifest.json')
    dialog=CatalogDialog(payload,bar_item_type=OHLCBarItem)
    dialog.resize(1360,840)
    dialog.show()
    screenshots={}
    for name,period in [('recent_bars',0),('formation_contacts',1)]:
        dialog.range_combo.setCurrentIndex(period)
        app.processEvents()
        path=OUT/'screenshots'/f'{name}.png'
        path.parent.mkdir(parents=True,exist_ok=True)
        assert dialog.grab().save(str(path))
        screenshots[name]={'path':path.relative_to(OUT).as_posix(),'sha256':sha(path)}
    save(OUT/'screenshots/report.json',dict(actual_Qt_render=True,price=dialog.selected_line.value(),
        market=payload['scope'],as_of_ms=payload['as_of_ms'],screenshots=screenshots,
        screenshot_is_historical_not_live=True))
    dialog.close()
    print('Saved two real Qt OHLC views.')


if __name__=='__main__':main()
