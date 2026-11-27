#!/usr/bin/env python3
"""Validate and execute the NVDA course against a cached REAL dataset, never a fixture."""
import argparse
import json
import os
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import nbformat
from nbclient import NotebookClient
from safe_options.course_data import load_course


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lesson',help='Optional filename prefix, e.g. 09')
    args=parser.parse_args()
    os.environ['COURSE_DATA_MODE']='replay'
    os.environ['MPLBACKEND']='Agg'
    for name,sub in [('MPLCONFIGDIR','matplotlib-cache'),('JUPYTER_RUNTIME_DIR','jupyter-runtime'),('IPYTHONDIR','ipython')]:
        os.environ[name]=str(ROOT/'reports/course-check'/sub)
        Path(os.environ[name]).mkdir(parents=True,exist_ok=True)
    bundle=load_course(ROOT,mode='replay')
    out=ROOT/'reports/executed_course'
    out.mkdir(parents=True,exist_ok=True)
    summary={'data_hash':bundle['bundle_sha256'],'observation_date':bundle['observation_date'],
             'basis':bundle['basis'],'lessons':[]}
    for path in sorted((ROOT/'notebooks/stock_options_course').glob((args.lesson or '')+'*.ipynb')):
        nb=nbformat.read(path,as_version=4)
        nbformat.validate(nb)
        for i,cell in enumerate(nb.cells):
            if cell.cell_type=='code':
                assert i and nb.cells[i-1].cell_type=='markdown',f'Missing explanation: {path}:{i}'
        start=time.monotonic()
        try:
            NotebookClient(nb,timeout=180,kernel_name='python3',resources={'metadata':{'path':str(path.parent)}}).execute()
            images=sum('image/png' in output.get('data',{}) for cell in nb.cells if cell.cell_type=='code' for output in cell.outputs)
            assert images>=1,f'No rendered chart in {path.name}'
        finally:
            nbformat.write(nb,out/path.name)
        summary['lessons'].append({'name':path.name,'seconds':round(time.monotonic()-start,2),'rendered_charts':images,'status':'PASS'})
        (out/'verification.json').write_text(json.dumps(summary,indent=2)+'\n')
        print(f'PASS {path.name} ({images} charts)',flush=True)
    assert summary['lessons'],'No matching notebooks'
    print('Executed',len(summary['lessons']),'notebooks using real',bundle['basis'],flush=True)

if __name__=='__main__':
    main()
