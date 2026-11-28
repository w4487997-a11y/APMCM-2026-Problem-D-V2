"""Independently recheck the saved local and SPQC Q3 follow-up samples."""

import csv
import json
from hashlib import sha256
from pathlib import Path
import numpy as np
from q3.model import load_pool
d=Path('experiments/q3/hardware_followup')
def load_json(p):
    return json.loads(p.read_text(encoding='utf-8'))
def digest(p):
    return sha256(p.read_bytes()).hexdigest()
base=load_json(d/'summary.json')
winner='a1_b6_g-3_u-1_b0_x2'
task=d/winner/'apmcm_q3_gap16_b6'
primary=task/'pool_08'/'spqc_hardware'
pools={code:load_pool(code) for code in ('08','12')}
axes={code:{(index_u,index_b):int(row['id']) for (index_u,index_b),row in p.cells.items()} for code,p in pools.items()}
def decode(matrix, samples, seats):
    data=samples.astype(np.int64)
    e=-np.sum((data@matrix)*data,axis=1)
    hit=(data[:,:-1]*data[:,-1,None])>0
    u,b=np.split(hit,[156],axis=1)
    count1,count2=u.sum(1),b.sum(1)
    ids=np.array([seats.get((i,j),-1) if c1==c2==1 else -1 for i,j,c1,c2 in zip(u.argmax(1),b.argmax(1),count1,count2)])
    return e,ids,count1,count2
report={'status':'PASS','local_validation':{},'hardware':{},'cloud_task':load_json(task/'cloud_task.json')}
for name, c in base['configurations'].items():
    f=d/name
    mat=f/'ising_hardware_int8.csv'
    assert digest(mat)==c['matrix_sha256']
    j=np.loadtxt(mat,delimiter=',',dtype=np.int64)
    with np.load(f/'raw_validation.npz',allow_pickle=False) as s:
        per=[]
        for samples,e in zip(s['spins'],s['energies'],strict=True):
            new_e,ids,_,_=decode(j, samples, axes['08'])
            np.testing.assert_array_equal(new_e,e)
            best=np.argsort(new_e,kind='stable')[:10]
            per.append((np.count_nonzero(ids>=0),np.count_nonzero(ids==13153),np.count_nonzero(ids[best]>=0),np.count_nonzero(ids[best]==13153)))
        vals=np.array(per)
        legal,hits,top_legal,top_hits=map(int,vals.sum(axis=0))
        a=c['validation']
        assert (legal,hits,top_legal,top_hits)==(a['legal'],a['hits'],a['top10_legal'],a['top10_hits'])
        report['local_validation'][name]={'seeds':len(vals),'samples':a['samples'],'legal':legal,'hits':hits,'top10_legal':top_legal,'top10_hits':top_hits,'raw_sha256':digest(f/'raw_validation.npz')}
spins=np.load(primary/'raw_spins.npy',allow_pickle=False)
sdk_energy=np.load(primary/'raw_reported_energies.npy',allow_pickle=False).reshape(-1)
for code in ('08','12'):
    q=task/f'pool_{code}'
    mat=q/'ising_hardware_int8.csv'
    ref=base['configurations'][winner]
    assert digest(mat)==ref['matrix_sha256']
    J=np.loadtxt(mat,delimiter=',',dtype=np.int64)
    e,ids,c1,c2=decode(J, spins, axes[code])
    np.testing.assert_array_equal(e,sdk_energy)
    p=pools[code]
    # The zero-bit reference has every decision spin -1 and reference spin +1.
    s0=np.full(J.shape[0],-1); s0[-1]=1
    field=J@s0
    legal_energies={cid:int(-s0@J@s0-4*field[u]-4*field[156+b]-8*J[u,156+b]) for (u,b),cid in axes[code].items()}
    emin=min(legal_energies.values())
    assert [cid for cid,energy in legal_energies.items() if energy==emin]==[13153]
    assert emin==ref[code]['optimum_ising_energy']
    r=q/'spqc_hardware'
    with (r/'decoded_spqc_samples.csv').open(encoding='utf-8',newline='') as f:
        for i,line in enumerate(csv.DictReader(f)):
            assert int(line['ising_energy'])==e[i] and int(line['count_group1'])==c1[i] and int(line['count_group2'])==c2[i]
            assert line['legal']==str(ids[i]>=0)
            assert line['id']==(str(ids[i]) if ids[i]>=0 else '')
    ss=load_json(r/'spqc_summary.json')
    assert (ss['legal_samples'],ss['oracle_hits'])==(np.count_nonzero(ids>=0),np.count_nonzero(ids==13153))
    report['hardware'][code]={'samples':len(ids),'legal':int(np.count_nonzero(ids>=0)),'hits':int(np.count_nonzero(ids==13153)),
                              'minimum_energy':int(e.min()),'enumerated_minimum_energy':emin,'matrix_sha256':digest(mat),
                              'same_platform_task':report['cloud_task']['task_name'],'raw_sha256':digest(primary/'raw_spins.npy'),
                              'decoded_csv_sha256':digest(r/'decoded_spqc_samples.csv')}
stored = load_json(d / 'independent_verification.json')
if report != stored:
    raise ValueError('Independent verification differs from the archived result')
print(json.dumps(report['hardware'], ensure_ascii=False, indent=2))
