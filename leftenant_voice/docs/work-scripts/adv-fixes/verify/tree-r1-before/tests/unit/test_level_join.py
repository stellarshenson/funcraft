"""The S2 Pro sentence join and level match: one gain per sentence, 0.4 s pauses, a peak at 0.98."""
import numpy as np

from speak_s2pro import MAX_BOOST_DB, PAUSE_SECONDS, PEAK_LIMIT, level_and_join, voiced_db

RATE = 16000


def tone(amplitude: float, seconds: float = 1.0) -> np.ndarray:
    """A constant tone of `amplitude` for `seconds`."""
    return np.full(int(RATE * seconds), amplitude, dtype=np.float32)


def test_voiced_db_measures_a_constant_tone():
    assert abs(voiced_db(tone(0.1), RATE) - (-20.0)) < 0.01


def test_voiced_db_ignores_pauses_below_the_floor():
    piece = np.concatenate([np.zeros(RATE // 2, dtype=np.float32), tone(0.1, 0.5)])
    assert abs(voiced_db(piece, RATE) - (-20.0)) < 0.01


def test_level_and_join_matches_every_piece_to_the_median_voiced_level():
    pieces = [tone(0.07), tone(0.1), tone(0.09)]  # within the boost cap of the median (0.09)
    joined = level_and_join(pieces, RATE)
    pause = int(PAUSE_SECONDS * RATE)
    step = len(pieces[0]) + pause
    measured = [voiced_db(joined[i * step:i * step + len(pieces[0])], RATE) for i in range(len(pieces))]
    assert max(measured) - min(measured) < 0.1
    assert abs(measured[0] - voiced_db(pieces[2], RATE)) < 0.1  # the median piece keeps its level
    assert len(joined) == len(pieces) * len(pieces[0]) + (len(pieces) - 1) * pause


def test_level_and_join_caps_a_positive_gain_but_not_an_attenuation():
    pieces = [tone(0.01), tone(1.0), tone(0.1)]
    joined = level_and_join(pieces, RATE)
    pause = int(PAUSE_SECONDS * RATE)
    step = len(pieces[0]) + pause
    quiet, loud = voiced_db(joined[:len(pieces[0])], RATE), voiced_db(joined[step:step + len(pieces[0])], RATE)
    assert abs(quiet - (voiced_db(pieces[0], RATE) + MAX_BOOST_DB)) < 0.1  # +20 dB wanted, +3 dB applied
    assert abs(loud - voiced_db(pieces[2], RATE)) < 0.1  # -20 dB wanted, applied in full


def test_level_and_join_holds_the_peak_at_the_limit():
    joined = level_and_join([tone(0.5), tone(2.0)], RATE)
    assert abs(np.abs(joined).max() - PEAK_LIMIT) < 1e-6
