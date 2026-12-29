import pathlib
import sys

import numpy as np
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from contour_simulator import ContourMapAnalyzer, WaterFlowSimulator
from run_simulation import create_sample_hill_contours

STEPS = {1: (0, 1), 2: (1, 1), 4: (1, 0), 8: (1, -1), 16: (0, -1), 32: (-1, -1), 64: (-1, 0), 128: (-1, 1)}


def flow(dem):
    dem = np.array(dem, dtype=float)
    grid = np.arange(dem.shape[0])
    sim = WaterFlowSimulator(dem, grid, grid)
    return sim.calculate_flow_direction(), sim


def test_hill_elevation_model():
    a = ContourMapAnalyzer(create_sample_hill_contours())
    assert a.dem.shape == (100, 100) and np.isfinite(a.dem).all() and a.dem.max() > a.dem.min()


def test_no_contours_gives_a_clear_error():
    with pytest.raises(ValueError, match="No contour data"):
        ContourMapAnalyzer({"contours": []})


def test_water_never_flows_uphill():
    dem = ContourMapAnalyzer(create_sample_hill_contours()).dem
    directions, _ = flow(dem)
    for (i, j), code in np.ndenumerate(directions):
        if code:
            di, dj = STEPS[code]
            assert dem[i + di, j + dj] < dem[i, j]


def test_a_pit_keeps_its_water():
    dem = [[9, 9, 9], [9, 1, 9], [9, 9, 9]]
    directions, sim = flow(dem)
    assert directions[1, 1] == 0 and sim.calculate_flow_accumulation().max() == 1


def test_steepest_slope_allows_for_diagonal_distance():
    dem = [[9, 9, 9], [9, 5, 2], [9, 9, 1.5]]  # east drops 3 over 1, south-east 3.5 over 1.41
    assert flow(dem)[0][1, 1] == 1
