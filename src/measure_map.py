"""Shared tick to measure mapping for the read-only review tools.

`note_text_review.py` labels every onset group with a measure and `measure_quality.py` groups its
issues by measure; both use `BarMap` so the same tick is never placed in two different measures.

* MIDI measure: `floor(tick / bar ticks) + 1`, counting from tick 0.
* position measure: `floor((tick - bar_one_tick) / bar ticks) + 1`, where `bar_one_tick` is the
  MIDI tick where display measure 1 starts (from the video project's `midi_bar_one_tick`). Lead-in
  bars therefore number 0 and below. This is the key used for the review records.
* display measure: position measure + `bar_offset`, the number the video, the score or the owner
  uses. `--bar-offset` and `--midi-bar-one-tick` describe the same shift in two different ways;
  `--midi-bar-one-tick` is exact when the lead-in is a whole number of bars.
* snap: an onset that starts within `snap_ticks` before a measure line is counted in the measure it
  anticipates. Only early onsets move forward; one exactly on the line stays where it is.
"""

from meter import bar_beats

DEFAULT_SNAP_BEATS = 1 / 16


def default_snap_ticks(ticks_per_beat):
    """The default snapping tolerance: 1/16 beat, which is 30 ticks at 480 PPQ."""
    return int(round(ticks_per_beat * DEFAULT_SNAP_BEATS))


class BarMap:
    """Place MIDI ticks in MIDI, position and display measures."""

    def __init__(self, ticks_per_beat, beats_per_bar, bar_one_tick=0, bar_offset=0, snap_ticks=0):
        if ticks_per_beat <= 0:
            raise ValueError('ticks_per_beat must be positive: {}'.format(ticks_per_beat))
        if beats_per_bar <= 0:
            raise ValueError('beats_per_bar must be positive: {}'.format(beats_per_bar))
        self.ticks_per_beat = ticks_per_beat
        self.beats_per_bar = beats_per_bar
        self.bar_ticks = int(round(beats_per_bar * ticks_per_beat))
        self.bar_one_tick = int(bar_one_tick)
        self.bar_offset = int(bar_offset)
        self.snap_ticks = int(snap_ticks)
        if self.snap_ticks < 0:
            raise ValueError('snap_ticks must not be negative: {}'.format(self.snap_ticks))
        if self.snap_ticks >= self.bar_ticks:
            raise ValueError('snap_ticks must stay below one bar of {} ticks: {}'.format(
                self.bar_ticks, self.snap_ticks))

    @classmethod
    def from_midi(cls, midi_file, bar_one_tick=0, bar_offset=0, snap_ticks=0):
        """BarMap for a MIDI file, using its PPQ and its first time signature."""
        return cls(midi_file.ticks_per_beat, bar_beats(midi_file), bar_one_tick, bar_offset, snap_ticks)

    def midi_measure(self, tick):
        """MIDI measure of a tick, counting from tick 0 with no offset or snap."""
        return int(tick // self.bar_ticks) + 1

    def position_measure(self, tick):
        """Position measure of a tick (display measure 1 starts at `bar_one_tick`)."""
        shifted = tick - self.bar_one_tick
        measure = shifted // self.bar_ticks + 1
        if self.snap_ticks and (self.bar_ticks - shifted % self.bar_ticks) <= self.snap_ticks:
            measure += 1
        return measure

    def display_measure(self, tick):
        """Display measure of a tick: position measure + `bar_offset`."""
        return self.position_measure(tick) + self.bar_offset

    def display_for_position(self, position):
        """Display measure number of a position measure number."""
        return position + self.bar_offset

    def measure_start_tick(self, position):
        """First tick of a position measure."""
        return self.bar_one_tick + (position - 1) * self.bar_ticks

    def midi_measure_of_position(self, position):
        """MIDI measure that a position measure starts in (`bar_one_tick` is expected on a bar line)."""
        return position + int(self.bar_one_tick // self.bar_ticks)

    def beat_in_bar(self, tick):
        """Beat within the measure the tick belongs to: 1.0 is the downbeat, below 1.0 shows an early onset.

        Both sides are divided before they are subtracted, so a tick that was not snapped keeps the
        beat value this tool has always printed.
        """
        downbeat = self.measure_start_tick(self.position_measure(tick)) / self.ticks_per_beat
        return tick / self.ticks_per_beat - downbeat + 1

    def label_at(self, position, show_midi=False):
        """Measure label such as `m20`, or `m20 (midi m22)` when both numberings are wanted."""
        if not show_midi or self.midi_measure_of_position(position) == self.display_for_position(position):
            return 'm{}'.format(self.display_for_position(position))
        return 'm{} (midi m{})'.format(self.display_for_position(position),
                                       self.midi_measure_of_position(position))

    def label(self, tick, show_midi=False):
        """Measure label for the measure a tick belongs to."""
        return self.label_at(self.position_measure(tick), show_midi)
