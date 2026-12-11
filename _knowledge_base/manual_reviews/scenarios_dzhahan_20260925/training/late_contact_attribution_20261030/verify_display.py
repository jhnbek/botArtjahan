"""Bind and render the verified archive after deciding the research candidate."""
import argparse
import os
import sys
from common import *


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--snapshot',required=True,type=Path)
    args=parser.parse_args()
    source=args.snapshot.resolve()
    assert source.is_relative_to(T)
    snapshot=read(source)
    manifest=dict(schema='saved_formation_catalog_display_v1',
        snapshot=dict(path=rel(source),sha256=sha(source)),
        market=dict(path=rel(MARKET),sha256=sha(MARKET)),
        scope=read(MARKET)['scope'],as_of_ms=snapshot['as_of_ms'])
    save(OUT/'display_manifest.json',manifest)
    sys.path.insert(0,str(ROOT/'knowledge_bot'))
    from catalog_data import load_catalog_review
    payload=load_catalog_review(manifest_path=OUT/'display_manifest.json')
    rows=payload['rows']
    checks=dict(
        all_native_selected_shown=sum(r['group']=='working' for r in rows)==len(snapshot['formation_catalog']['native_working_records']),
        all_proved_groups_shown=sum(r['group']=='formation' for r in rows)==len(snapshot['formation_catalog']['proved_formation_records']),
        all_entry_permissions_false=all(r['readiness']['entry_allowed'] is False for r in rows),
        all_order_permissions_false=all(r['readiness']['automatic_orders_allowed'] is False for r in rows),
        historical_archive_visible=payload['historical_review'] is True and bool(payload['as_of_label']),
        real_market_bars_used=len(payload['bars'])==snapshot['closed_D1_count'])
    assert all(checks.values()),checks
    os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
    from PySide6 import QtWidgets,QtGui
    from catalog_dialog import CatalogDialog
    from desktop_app import OHLCBarItem
    app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    if not QtGui.QFontDatabase.families():
        font=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts/segoeui.ttf'
        families=QtGui.QFontDatabase.applicationFontFamilies(QtGui.QFontDatabase.addApplicationFont(str(font)))
        assert families
        app.setFont(QtGui.QFont(families[0],10))
    dialog=CatalogDialog(payload,bar_item_type=OHLCBarItem)
    dialog.resize(1360,840);dialog.show();app.processEvents()
    # Select the new actual native PN-held certificate, not a hard-coded price.
    proofs=snapshot['formation_catalog']['proved_formation_records']
    target=next(r['price'] for r in proofs if r['certificate']['schema']=='independent_ordinary_held_limit_under_foreign_PN_chop_v1')
    target_index=next(i for i,r in enumerate(rows) if r['price']==target and r['group']=='formation')
    dialog.table.selectRow(target_index)
    dialog.range_combo.setCurrentIndex(1);app.processEvents()
    capture=OUT/'screenshots/PN_held_formation.png';capture.parent.mkdir(exist_ok=True)
    assert dialog.grab().save(str(capture))
    checks['new_PN_group_selected_in_actual_Qt']=abs(dialog.selected_line.value()-target)<1e-8
    assert all(checks.values()),checks
    dialog.close()
    save(OUT/'display_verification.json',dict(checks=checks,all_checks_passed=True,
        snapshot=manifest['snapshot'],manifest_sha256=sha(OUT/'display_manifest.json'),
        source_hashes={rel(ROOT/'knowledge_bot'/f):sha(ROOT/'knowledge_bot'/f) for f in ('catalog_data.py','catalog_readiness.py','catalog_dialog.py')},
        row_count=len(rows),working_count=sum(r['group']=='working' for r in rows),
        formation_count=sum(r['group']=='formation' for r in rows),
        pending_count=payload['pending_candidate_count'],as_of_ms=payload['as_of_ms'],
        screenshot=dict(path=rel(capture),sha256=sha(capture)),
        rows=[dict(price=r['price'],group=r['group'],status=r['readiness']['status']) for r in rows],
        automatic_trading_enabled=False))
    print('Display verified:',len(rows),'rows;',target,'shown in actual Qt OHLC view.')


if __name__=='__main__':main()
