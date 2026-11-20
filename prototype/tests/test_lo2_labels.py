"""One synthetic, source-backed logging example; no real training fixtures."""
import hashlib
import json
import pandas as pd
from src.data.lo2 import reconstruct


def test_observed_failure_ignores_folder_tags_and_resets_after_ties(tmp_path):
    raw=tmp_path/'raw';raw.mkdir();out=tmp_path/'out'
    (raw/'locust_client.py').write_text('''
def get_client_200(self):
    with self.client.get('/oauth2/client') as r:
        if r.status_code == 200:
            logging.info('Success')
        else:
            logging.warning('Failure')
''')
    p=raw/'LO2_run_1--deliberate_error.log'
    messages=[('001','INFO','Success'),('002','WARNING','Unexpected status code: 500'),
              ('003','INFO','Success'),('003','INFO','Success'),('004','INFO','Success')]
    p.write_text(''.join(f'[2025-01-01 00:00:00,{ms}] test/{level}/root: get_client_200 - {text}\n' for ms,level,text in messages))
    (raw/'manifest.json').write_text(json.dumps([{'file':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}]))
    audit=reconstruct(raw,out);frame=pd.read_csv(out/'lo2_events.csv')
    assert frame.label.tolist()==[0,1,0]
    assert audit[0]['ambiguous_time_or_status']==2
    assert frame.stream.iloc[0]!=frame.stream.iloc[-1]
    assert 'status' not in frame and 'task' not in frame
