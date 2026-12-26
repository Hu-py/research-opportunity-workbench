from unittest.mock import patch
from datetime import datetime
import test_app
import app


class Research(test_app.unittest.TestCase):
    setUp = test_app.Tests.setUp
    def test_memory(self):
        c=self.client
        c.post('/settings',json={'profile':'study'})
        r=c.post('/run',json={'query':'urban'}).json()
        url='/feedback/'+str(r['id'])
        c.post(url,json={'decision':'修改','note':'spatial split'})
        self.assertEqual(app.memory()['feedback'][0]['note'],'spatial split')
        self.assertEqual(app.memory()['profile'],'study')
        c.post(url,json={'decision':'移除'})
        self.assertFalse(app.memory()['feedback'])

    @patch.dict('os.environ',OPENALEX_API_KEY='test')
    @patch('app.now',return_value=datetime(2026,12,21,9))
    def test_week(self,clock):
        with patch('app.retrieve',return_value=([], 'week')) as fetch:
            app.tick()
            fetch.assert_not_called()
            self.client.post('/settings',json={'topic':'urban','monitor':True})
            app.tick()
            app.tick()
            self.assertEqual(len(app.history()['runs']),2)
            self.assertEqual(fetch.call_count,1)
            clock.return_value=datetime(2026,12,22,9)
            app.tick()
            self.assertEqual(len(app.history()['runs']),3)

    @patch.dict('os.environ',DEEPSEEK_API_KEY='test')
    def test_compare(self):
        papers,_=app.retrieve(app.Task(query='urban'))
        pid=papers[0]['id']
        def model(prompt,ctx):
            if 'tools 数组' in prompt:
                self.assertEqual(ctx['context'],{})
                return dict(goal='study',roles=['critic','other'],tools=['venues','shell'])
            if 'note' in prompt and 'execution_plan' not in prompt:
                return dict(note='review',paper_ids=[pid])
            return dict(summary='test',paper_ids=[pid],dataset_ids=[],
                execution_plan=dict(study_type='empirical',unit_of_analysis='person',outcome_field='income',
                baseline_method='mean',evaluation_metric='MAE',split_strategy='random',
                steps=['prepare rows','test predictions'],dataset_field_map=[]))
        with patch('app.call_model',side_effect=model) as llm,patch('app.retrieve',return_value=(papers,'')) as fetch:
            x=self.client.post('/run',json=dict(query='urban',strategy='compare',analyze=True)).json()
            self.assertEqual(fetch.call_count,1)
            self.assertEqual(list(x['planning']['tools']),['venues'])
            self.assertEqual([a['calls'] for a in x['comparison']],[1,3,2])
            self.assertEqual(x['calls'],llm.call_count)
            self.assertEqual([a['citations'] for a in x['comparison']],[[pid]]*3)
