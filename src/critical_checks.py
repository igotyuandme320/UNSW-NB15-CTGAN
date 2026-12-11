"""Small behavioral checks for label integrity and semantic postprocessing."""
import pandas as pd
import numpy as np
from common import load_train, repair, CONFIG

def main():
    train = load_train()
    rows = train.groupby('attack_cat', group_keys=False).head(1).copy().reset_index(drop=True)
    rows['label'] = 99
    rows['spkts'] = rows['spkts'].astype(float)
    rows['is_ftp_login'] = rows['is_ftp_login'].astype(float)
    rows.loc[0, 'spkts'] = -2.5
    rows.loc[1, 'spkts'] = 2.25
    rows.loc[2, 'sttl'] = 999
    rows.loc[3, 'dur'] = np.inf
    rows.loc[4, 'proto'] = '__illegal_protocol__'
    rows.loc[5, 'is_ftp_login'] = 4
    rows.loc[6, 'is_ftp_login'] = 1 - 1e-8
    rows.loc[7, 'is_ftp_login'] = 2.5
    clean, changed, invalid = repair(rows, train)
    assert invalid.sum() == 3 and changed.sum() >= 4
    assert clean.loc[0, 'spkts'] == 0 and clean.loc[1, 'spkts'] == 2
    assert clean.loc[2, 'sttl'] == 255 and clean.loc[5, 'is_ftp_login'] == 4
    assert clean.loc[6, 'is_ftp_login'] == 1 and 7 not in clean.index
    assert clean.attack_cat.equals(rows.loc[clean.index, 'attack_cat'])
    assert clean.label.eq(clean.attack_cat.ne('Normal').astype(int)).all()
    assert CONFIG['integer_tolerance'] == 1e-6
    print('Passed: nonfinite/unseen rejection, nonnegative/integer/semantic repairs, FTP 4 preserved, actual attack_cat unchanged, label derived.')

if __name__ == '__main__':
    main()
