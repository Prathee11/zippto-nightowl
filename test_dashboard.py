"""Run from the app directory with python -m unittest -v test_dashboard."""
from pathlib import Path
import json
import unittest
import pandas as pd
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).parent
class DashboardTests(unittest.TestCase):
    def test_assignment_counts_and_calendar(self):
        data = pd.read_csv(ROOT / 'dashboard_data.csv.gz')
        nights = data[data.night.eq(1) & data.post.eq(1)]
        cal = pd.read_csv(ROOT / 'store_nights.csv')
        users = pd.read_csv(ROOT / 'exp_users.csv').set_index('grp').users
        self.assertEqual(len(data),316981)
        self.assertEqual(len(nights),29343)
        self.assertEqual(len(cal),896)
        self.assertEqual(cal.fixed_cost.sum(),2060800)
        self.assertEqual(cal.orders.sum(),len(nights))
        self.assertAlmostEqual(cal.contribution.sum()/len(nights),-21.52,places=2)
        packet=json.loads((ROOT / 'experiment_results.json').read_text())
        self.assertEqual(packet['assigned'],users.to_dict())
        rates=nights.groupby("grp").size()/users
        self.assertAlmostEqual((rates.free_delivery/rates.control-1)*100,14.85,places=2)
        self.assertEqual(len(pd.read_csv(ROOT/'answer_table.csv')),12)
        self.assertEqual(len(packet['weekly']),8)

    def test_filters_and_study(self):
        app=AppTest.from_file(str(ROOT/'app.py'),default_timeout=75).run()
        def visit(name):
            app.button(key='nav_'+name).click().run()
            self.assertFalse(app.exception)
        for group in ['control','free_delivery']:
            app.multiselect(key='f_grp').set_value([group])
            app.selectbox(key='f_mode').select('Single week').run()
            self.assertFalse(app.exception)
            visit('Experiment')
            self.assertEqual([w.value for w in app.metric],['0.7467','0.6501','+14.85%'])
            self.assertTrue(any('Night conversion' in m.value for m in app.markdown))
            self.assertFalse(any(ms.key=='f_grp' for ms in app.multiselect))
            visit('Unit economics')
            self.assertEqual(app.multiselect(key='f_grp').value,[group])
            self.assertEqual(app.selectbox(key='f_mode').value,'Single week')
            self.assertFalse(any('break-even' in (m.delta or '') for m in app.metric))
        app.text_input(key="f_q").input("NO-MATCH-HERE").run()
        self.assertTrue(app.warning)
        visit('Experiment')
        self.assertEqual(app.metric[-1].value,'+14.85%')
        visit('Ask the data')
        app.chat_input[0].set_value("Q12").run()
        self.assertFalse(app.exception)
        self.assertTrue(any('14.85' in m.value for m in app.markdown))
        visit('Overview')
        self.assertEqual(app.text_input(key="f_q").value,"NO-MATCH-HERE")
        next(x for x in app.button if x.label=="Reset filters").click().run()
        visit("Unit economics")
        self.assertEqual([m.value for m in app.metric],["₹48.7","48","33"])

if __name__=='__main__':
    unittest.main()
