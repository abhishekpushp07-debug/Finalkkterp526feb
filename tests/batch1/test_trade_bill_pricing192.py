"""UNIT production Decimal.js pricing ↔ exact native schema; SIMULATED upload503 only."""
import copy
import json
import subprocess
import sys
from pathlib import Path
import pytest
sys.path.insert(0,'/app/backend')
from routers.transactions import BillRequest
from transaction_validation import validate_invoice
from trade_ui_journey import BASE_URL

def javascript(payload):
    result=subprocess.run(['node',str(Path(__file__).with_name('trade_bill_pricing_unit.cjs'))],input=json.dumps(payload),text=True,capture_output=True,check=True)
    return json.loads(result.stdout)

@pytest.mark.parametrize('discount_type,discount_value',[('flat','0.01'),('percent','25')])
def test_production_half_paise_lines_tax_charges_discount_schema(discount_type,discount_value):
    form={'line_items':[{'item_name':'SIMULATED unit service','track_inventory':False,'quantity':'0.1','rate':'0.05','tax_percent':'50'} for _ in range(2)],'discount_type':discount_type,'discount_value':discount_value,'transport_charge':'0.005','labour_charge':'0.005','other_charge':'0.005','gst_percent':'18'}
    result=javascript({'mode':'pricing','form':form});totals=result['totals']
    assert result['lines']==[{'amount':0.01,'tax_amount':0.01,'total_amount':0.02}]*2
    assert totals=={'subtotal':0.02,'lineTax':0.02,'discountAmt':0.01,'charges':0.03,'gstAmt':0.01,'grandTotal':0.07}
    payload={**form,'bill_date':'2026-04-10','bill_type':'labour_bill','site_id':'UNIT_NOT_PERSISTED','party_id':'UNIT_NOT_PERSISTED','party_type':'labour_contractor','subtotal':totals['subtotal'],'discount_amount':totals['discountAmt'],'gst_amount':totals['gstAmt'],'tax_amount':0.03,'total_amount':0.02,'grand_total':totals['grandTotal'],'line_items':[{**line,**priced} for line,priced in zip(form['line_items'],result['lines'])]}
    for operation in ['create','edit']:
        request=BillRequest(**copy.deepcopy(payload));validate_invoice(request,is_bill=True)
        assert (request.subtotal,request.tax_amount,request.total_amount,request.grand_total)==(0.02,0.03,0.02,0.07),operation
        assert [l.track_inventory for l in request.line_items]==[False,False]

@pytest.mark.parametrize('physical',[True,False,None])
def test_production_material_create_edit_physical_flag_preserved(physical):
    line={'item_id':'UNIT_MATERIAL','item_name':'UNIT material','track_inventory':physical,'quantity':'0.1','rate':'0.05','tax_percent':0}
    result=javascript({'mode':'pricing','form':{'line_items':[line]}})
    assert result['lines'][0]['amount']==0.01 and result['totals']['grandTotal']==0.01
    payload={'bill_date':'2026-04-10','bill_type':'supplier_bill','site_id':'UNIT_ONLY','party_id':'UNIT_ONLY','party_type':'supplier','line_items':[{**line,**result['lines'][0]}],'subtotal':0.01,'grand_total':0.01}
    for operation in ['create','edit']:
        request=BillRequest(**copy.deepcopy(payload));validate_invoice(request,is_bill=True)
        assert request.line_items[0].track_inventory is (True if physical is None else physical),operation

def test_SIMULATED_queued_upload503_counted_failed_not_success():
    result=javascript({'mode':'upload','base_url':BASE_URL})
    assert result=={'label':'SIMULATED','success':0,'failed':1}