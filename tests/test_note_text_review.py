"""Note text lines are labelled and filtered in display measures; the MIDI is never modified."""

import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

import mido

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from hand_split_channels import CHANNELS
import measure_quality
import note_text_review

DATA_REPO = Path(__file__).resolve().parents[2] / 'piano-midi-cleanup-data'
TICKS_PER_BEAT = 480
BAR = 1920
RIGHT = CHANNELS['right']


def write_midi(path, notes, time_signature=(4, 4), ticks_per_beat=TICKS_PER_BEAT):
    """notes: (start tick, length in ticks, pitch), optionally followed by a channel."""
    events = []
    for start, length, pitch, *channel in notes:
        channel = channel[0] if channel else RIGHT
        events.append((start, 1, mido.Message('note_on', channel=channel, note=pitch, velocity=80)))
        events.append((start + length, 0, mido.Message('note_off', channel=channel, note=pitch)))
    midi = mido.MidiFile(ticks_per_beat=ticks_per_beat)
    track = mido.MidiTrack([mido.MetaMessage('set_tempo', tempo=500000, time=0),
                            mido.MetaMessage('time_signature', numerator=time_signature[0],
                                             denominator=time_signature[1], time=0)])
    midi.tracks.append(track)
    now = 0
    for tick, _, message in sorted(events, key=lambda event: event[:2]):
        track.append(message.copy(time=tick - now))
        now = tick
    midi.save(path)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class NoteTextBarTest(unittest.TestCase):
    def setUp(self):
        DATA_REPO.mkdir(exist_ok=True)
        self.folder = tempfile.TemporaryDirectory(dir=DATA_REPO)
        self.midi = str(Path(self.folder.name) / 'song.mid')

    def tearDown(self):
        self.folder.cleanup()

    def lines(self, notes, **options):
        signature = options.pop('time_signature', (4, 4))
        write_midi(self.midi, notes, signature)
        return note_text_review.note_text_lines(self.midi, **options)

    def test_the_default_output_is_still_the_midi_measures(self):
        notes = [(0, 240, 60), (2400, 2400, 64), (7680, 240, 67)]
        self.assertEqual(self.lines(notes), [
            'm1 beat 1.00  RC4(0.50b)',
            'm2 beat 2.00  RE4(5.00b)',
            'm5 beat 1.00  RG4(0.50b)',
        ])

    def test_empty_and_sustaining_bars_are_labelled_on_request(self):
        notes = [(0, 240, 60), (2400, 2400, 64), (7680, 240, 67)]
        self.assertEqual(self.lines(notes, show_empty_bars=True), [
            'm1 beat 1.00  RC4(0.50b)',
            'm2 beat 2.00  RE4(5.00b)',
            'm3 [no onsets] sustaining: E4',
            'm4 [empty]',
            'm5 beat 1.00  RG4(0.50b)',
        ])

    def test_lead_in_bars_appear_below_one_with_a_bar_one_tick(self):
        lines = self.lines([(3840, 240, 60)], bar_one_tick=3840, show_empty_bars=True)
        self.assertEqual(lines, ['m-1 [empty]', 'm0 [empty]', 'm1 beat 1.00  RC4(0.50b)'])

    def test_bar_offset_relabels_and_filters_display_measures(self):
        notes = [(0, 240, 60), (BAR, 240, 64)]
        self.assertEqual(self.lines(notes, bar_offset=-2), [
            'm-1 beat 1.00  RC4(0.50b)',
            'm0 beat 1.00  RE4(0.50b)',
        ])
        self.assertEqual(self.lines(notes, bars=(0, 0), bar_offset=-2), ['m0 beat 1.00  RE4(0.50b)'])
        self.assertEqual(self.lines(notes, bars=(2, 2)), ['m2 beat 1.00  RE4(0.50b)'])

    def test_early_downbeats_move_only_when_snapping_is_asked_for(self):
        notes = [(0, 240, 60), (BAR - 7, 240, 62), (2 * BAR - 22, 240, 64),
                 (3 * BAR - 26, 240, 65), (4 * BAR, 240, 67)]
        self.assertEqual(self.lines(notes), [
            'm1 beat 1.00  RC4(0.50b)',
            'm1 beat 4.99  RD4(0.50b)',
            'm2 beat 4.95  RE4(0.50b)',
            'm3 beat 4.95  RF4(0.50b)',
            'm5 beat 1.00  RG4(0.50b)',
        ])
        self.assertEqual(self.lines(notes, snap_ticks=30), [
            'm1 beat 1.00  RC4(0.50b)',
            'm2 beat 0.99  RD4(0.50b)',
            'm3 beat 0.95  RE4(0.50b)',
            'm4 beat 0.95  RF4(0.50b)',
            'm5 beat 1.00  RG4(0.50b)',
        ])
        self.assertEqual(self.lines(notes, snap_ticks=10)[2], 'm2 beat 4.95  RE4(0.50b)')

    def test_a_song_with_two_lead_in_bars_reaches_the_video_measures(self):
        notes = [(3833, 240, 69), (38378, 240, 54), (40558, 240, 69), (40558, 240, 81)]
        self.assertEqual(self.lines(notes, bar_one_tick=3840, snap_ticks=30, show_midi_bars=True), [
            'm1 (midi m3) beat 0.99  RA4(0.50b)',
            'm19 (midi m21) beat 0.95  RF#3(0.50b)',
            'm20 (midi m22) beat 1.50  RA4(0.50b) RA5(0.50b)',
        ])

    def test_three_four_and_six_eight_bars_are_counted_by_their_own_bar_length(self):
        self.assertEqual(self.lines([(4320, 240, 60)], time_signature=(3, 4)), ['m4 beat 1.00  RC4(0.50b)'])
        self.assertEqual(self.lines([(2880, 240, 60)], time_signature=(6, 8)), ['m3 beat 1.00  RC4(0.50b)'])

    def test_the_review_and_the_note_text_use_the_same_measures(self):
        notes = [(3833, 240, 69), (38378, 240, 54), (40558, 240, 69), (40558, 240, 81)]
        write_midi(self.midi, notes)
        review = measure_quality.analyze(self.midi, bar_one_tick=3840, snap_ticks=30)
        lines = note_text_review.note_text_lines(self.midi, bar_one_tick=3840, snap_ticks=30)
        self.assertEqual({measure['display_measure'] for measure in review['measures']},
                         {int(line.split()[0][1:]) for line in lines})
        octave = next(measure for measure in review['measures'] if measure['display_measure'] == 20)
        self.assertEqual(octave['midi_measure'], 22)

    def test_reading_never_modifies_the_midi(self):
        write_midi(self.midi, [(0, 240, 60), (2 * BAR, 240, 64)])
        before = sha256(self.midi)
        note_text_review.note_text_lines(self.midi, bar_offset=-2, bar_one_tick=3840, snap_ticks=30,
                                         show_empty_bars=True, show_midi_bars=True)
        self.assertEqual(sha256(self.midi), before)


class NoteTextCommandLineTest(unittest.TestCase):
    def setUp(self):
        DATA_REPO.mkdir(exist_ok=True)
        self.folder = tempfile.TemporaryDirectory(dir=DATA_REPO)
        self.midi = str(Path(self.folder.name) / 'song.mid')
        write_midi(self.midi, [(0, 240, 60), (BAR - 22, 240, 64)])

    def tearDown(self):
        self.folder.cleanup()

    def run_main(self, *arguments):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = note_text_review.main([self.midi] + list(arguments))
        self.assertEqual(code, 0)
        return output.getvalue()

    def test_snap_ticks_without_a_value_uses_the_default_tolerance(self):
        self.assertIn('m2 beat 0.95', self.run_main('--snap-ticks'))
        self.assertIn('m1 beat 4.95', self.run_main())

    def test_the_text_and_the_quality_report_share_the_numbering(self):
        json_path = str(Path(self.folder.name) / 'review.json')
        report = self.run_main('--bar-offset', '-2', '--midi-bar-one-tick', '3840', '--snap-ticks',
                              '--show-midi-bar-numbers', '--show-empty-bars',
                              '--quality-json', json_path)
        self.assertIn('Writing quality JSON', report)
        result = json.loads(Path(json_path).read_text(encoding='utf-8'))
        self.assertEqual(result['inputs']['bar_offset'], -2)
        self.assertEqual(result['inputs']['midi_bar_one_tick'], 3840)
        self.assertEqual(result['inputs']['snap_ticks'], 30)


if __name__ == '__main__':
    unittest.main()
