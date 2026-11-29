"""`BarMap` is the one place that decides which measure a MIDI tick belongs to."""

from pathlib import Path
import sys
import tempfile
import unittest

import mido

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from measure_map import BarMap, default_snap_ticks

DATA_REPO = Path(__file__).resolve().parents[2] / 'piano-midi-cleanup-data'
TICKS_PER_BEAT = 480
BAR = 1920


class BarMapTest(unittest.TestCase):
    def test_without_options_the_measures_are_the_midi_measures(self):
        bar_map = BarMap(TICKS_PER_BEAT, 4)
        for tick, measure in ((0, 1), (BAR - 1, 1), (BAR, 2), (2 * BAR, 3)):
            self.assertEqual(bar_map.midi_measure(tick), measure)
            self.assertEqual(bar_map.position_measure(tick), measure)
            self.assertEqual(bar_map.display_measure(tick), measure)
        self.assertEqual(bar_map.beat_in_bar(0), 1.0)
        self.assertEqual(bar_map.beat_in_bar(960), 3.0)
        self.assertEqual(bar_map.label(0), 'm1')

    def test_an_onset_exactly_on_the_measure_line_does_not_move(self):
        bar_map = BarMap(TICKS_PER_BEAT, 4, snap_ticks=default_snap_ticks(TICKS_PER_BEAT))
        self.assertEqual(bar_map.position_measure(BAR), 2)
        self.assertEqual(bar_map.beat_in_bar(BAR), 1.0)
        self.assertEqual(bar_map.position_measure(0), 1)

    def test_early_onsets_snap_into_the_measure_they_anticipate(self):
        bar_map = BarMap(TICKS_PER_BEAT, 4, snap_ticks=default_snap_ticks(TICKS_PER_BEAT))
        self.assertEqual(default_snap_ticks(TICKS_PER_BEAT), 30)
        for early, beat in ((7, 0.985), (22, 0.954), (26, 0.946)):
            self.assertEqual(bar_map.position_measure(BAR - early), 2, '{} ticks early'.format(early))
            self.assertAlmostEqual(bar_map.beat_in_bar(BAR - early), beat, places=3)

    def test_an_onset_outside_the_tolerance_stays(self):
        bar_map = BarMap(TICKS_PER_BEAT, 4, snap_ticks=default_snap_ticks(TICKS_PER_BEAT))
        self.assertEqual(bar_map.position_measure(BAR - 31), 1)
        self.assertAlmostEqual(bar_map.beat_in_bar(BAR - 31), 4.935, places=3)

    def test_snapping_is_off_when_no_tolerance_is_given(self):
        bar_map = BarMap(TICKS_PER_BEAT, 4)
        self.assertEqual(bar_map.position_measure(BAR - 22), 1)
        self.assertAlmostEqual(bar_map.beat_in_bar(BAR - 22), 4.954, places=3)

    def test_bar_one_tick_puts_the_first_sounding_bar_at_one(self):
        bar_map = BarMap(TICKS_PER_BEAT, 4, bar_one_tick=3840)
        self.assertEqual(bar_map.position_measure(0), -1)
        self.assertEqual(bar_map.position_measure(1920), 0)
        self.assertEqual(bar_map.position_measure(3840), 1)
        self.assertEqual(bar_map.position_measure(40558), 20)
        self.assertEqual(bar_map.midi_measure(40558), 22)
        self.assertEqual(bar_map.midi_measure_of_position(20), 22)
        self.assertEqual(bar_map.label_at(20), 'm20')
        self.assertEqual(bar_map.label_at(20, show_midi=True), 'm20 (midi m22)')

    def test_bar_offset_shifts_only_the_display_number(self):
        bar_map = BarMap(TICKS_PER_BEAT, 4, bar_offset=-2)
        self.assertEqual(bar_map.position_measure(40558), 22)
        self.assertEqual(bar_map.display_measure(40558), 20)
        self.assertEqual(bar_map.label_at(22, show_midi=True), 'm20 (midi m22)')

    def test_an_early_downbeat_after_lead_in_bars_lands_on_the_display_measure(self):
        """The first note of a song written with two lead-in bars, arriving a few ticks early."""
        plain = BarMap(TICKS_PER_BEAT, 4, bar_one_tick=3840)
        snapped = BarMap(TICKS_PER_BEAT, 4, bar_one_tick=3840, snap_ticks=30)
        self.assertEqual(plain.display_measure(3833), 0)
        self.assertEqual(snapped.display_measure(3833), 1)
        self.assertEqual(plain.display_measure(38378), 18)
        self.assertEqual(snapped.display_measure(38378), 19)
        self.assertAlmostEqual(snapped.beat_in_bar(38378), 0.954, places=3)
        self.assertEqual(snapped.display_measure(40558), 20)

    def test_the_tolerance_is_a_fraction_of_a_beat_not_of_a_bar(self):
        self.assertEqual(default_snap_ticks(TICKS_PER_BEAT), 30)
        self.assertEqual(default_snap_ticks(960), 60)
        self.assertEqual(default_snap_ticks(1440), 90)

    def test_a_three_beat_bar_is_counted_by_its_own_bar_length(self):
        bar_map = BarMap(TICKS_PER_BEAT, 3)
        self.assertEqual(bar_map.bar_ticks, 1440)
        self.assertEqual(bar_map.position_measure(4319), 3)
        self.assertEqual(bar_map.position_measure(4320), 4)
        snapped = BarMap(TICKS_PER_BEAT, 3, snap_ticks=default_snap_ticks(TICKS_PER_BEAT))
        self.assertEqual(snapped.position_measure(4320 - 7), 4)
        self.assertAlmostEqual(snapped.beat_in_bar(4320 - 7), 0.985, places=3)

    def test_a_tolerance_of_a_whole_bar_is_rejected(self):
        with self.assertRaises(ValueError):
            BarMap(TICKS_PER_BEAT, 4, snap_ticks=BAR)
        with self.assertRaises(ValueError):
            BarMap(TICKS_PER_BEAT, 4, snap_ticks=-1)


class BarMapFromMidiTest(unittest.TestCase):
    def setUp(self):
        DATA_REPO.mkdir(exist_ok=True)
        self.folder = tempfile.TemporaryDirectory(dir=DATA_REPO)

    def tearDown(self):
        self.folder.cleanup()

    def write_midi(self, numerator, denominator, ticks_per_beat=TICKS_PER_BEAT):
        path = str(Path(self.folder.name) / 'song.mid')
        midi = mido.MidiFile(ticks_per_beat=ticks_per_beat)
        midi.tracks.append(mido.MidiTrack([
            mido.MetaMessage('set_tempo', tempo=500000, time=0),
            mido.MetaMessage('time_signature', numerator=numerator, denominator=denominator, time=0),
        ]))
        midi.save(path)
        return path

    def test_from_midi_uses_the_file_ppq_and_time_signature(self):
        self.assertEqual(BarMap.from_midi(mido.MidiFile(self.write_midi(3, 4))).beats_per_bar, 3)
        self.assertEqual(BarMap.from_midi(mido.MidiFile(self.write_midi(6, 8))).bar_ticks, 1440)
        self.assertEqual(BarMap.from_midi(mido.MidiFile(self.write_midi(4, 4))).bar_ticks, 1920)
        self.assertEqual(BarMap.from_midi(mido.MidiFile(self.write_midi(4, 4))).snap_ticks, 0)


if __name__ == '__main__':
    unittest.main()
