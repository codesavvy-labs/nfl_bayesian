import numpy as np
import pandas as pd
from model import *

def test_data():
    g=prepare_data(); d,t=stan_data(g)
    assert len(t)==32 and d['N']==len(g)
    assert g.date.max()<pd.Timestamp('2024-01-13')
    assert not g.duplicated(['date','home_team','away_team']).any()
    assert rankings(g).wins.sum()==(g.home_total_points!=g.away_total_points).sum()

def test_points():
    assert points(dict(zip(METRICS,[1,2,1,1,2,1])))==27

def test_simulation():
    p={'home_advantage':np.zeros(5),'p_extra_point':np.full(5,.9)}
    for m in METRICS:
        p['att_'+m]=np.zeros((5,2)); p['def_'+m]=np.zeros((5,2)); p[INTERCEPTS[m]]=np.zeros(5)
    a=simulate_matchup('A','B',p,['A','B'],200,42)
    b=simulate_matchup('A','B',p,['A','B'],200,42)
    pd.testing.assert_frame_equal(a,b)
    assert (a[['home_points','away_points']]>=0).all().all()
    assert np.isclose(calculate_metrics(a).iloc[:3].sum(),1)

def test_metrics():
    r=pd.DataFrame({'home_points':[21,14,7],'away_points':[14,21,7]})
    m=calculate_metrics(r); assert m.home_win_prob==1/3 and m.tie_prob==1/3 and m.full_game_total==35
    
def test_identical_teams():
    p = {
        'home_advantage': np.zeros(5),
        'p_extra_point': np.full(5, 0.9)
    }

    for m in METRICS:
        p['att_' + m] = np.zeros((5, 2))
        p['def_' + m] = np.zeros((5, 2))
        p[INTERCEPTS[m]] = np.zeros(5)

    results = simulate_matchup(
        'A', 'A', p, ['A', 'B'], 200, 42
    )

    assert len(results) == 200