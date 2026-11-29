import argparse
import sys

import mido

from hand_split_channels import CHANNELS, collect_notes, group_notes
from measure_map import BarMap, default_snap_ticks
from midi_stats import note_name


HAND_LABELS = {
    CHANNELS['right']: 'R',
    CHANNELS['second_right']: 'R2',
    CHANNELS['second_left']: 'L2',
    CHANNELS['left']: 'L',
}


def hand_label(channel):
    return HAND_LABELS.get(channel, '?')


def parse_bars(text):
    first, _, last = text.partition('-')
    return int(first), int(last or first)


def note_text_lines(midi_path, bars=None, bar_offset=0, bar_one_tick=0, snap_ticks=0,
                    show_empty_bars=False, show_midi_bars=False):
    """One line per onset group: bar, beat, then hand, pitch and length in beats for each note, low to high.

    With the default arguments the bar is the MIDI measure and the output is what this tool always
    printed. `bar_offset` and `bar_one_tick` move the labels onto the video or score numbering (and
    `bars` filters on that same numbering), `snap_ticks` moves an onset that starts just before a
    measure line into the measure it anticipates, and the two `show_*` flags add the extra lines and
    the second numbering. `snap_ticks=None` means the 1/16 beat default.
    """
    midi_file = mido.MidiFile(midi_path)
    ticks_per_beat = midi_file.ticks_per_beat
    if snap_ticks is None:
        snap_ticks = default_snap_ticks(ticks_per_beat)
    bar_map = BarMap.from_midi(midi_file, bar_one_tick=bar_one_tick, bar_offset=bar_offset,
                               snap_ticks=snap_ticks)
    notes = collect_notes(midi_file)
    lines_by_measure = {}
    for group in group_notes(notes):
        tick = group[0]['start_ticks']
        position = bar_map.position_measure(tick)
        if bars and not bars[0] <= bar_map.display_for_position(position) <= bars[1]:
            continue
        cells = ['{}{}({:.2f}b)'.format(
            hand_label(note['start_message'].channel),
            note_name(note['note']),
            (note['end_ticks'] - note['start_ticks']) / ticks_per_beat,
        ) for note in sorted(group, key=lambda note: note['note'])]
        lines_by_measure.setdefault(position, []).append('{} beat {:.2f}  {}'.format(
            bar_map.label_at(position, show_midi_bars), bar_map.beat_in_bar(tick), ' '.join(cells)))

    if show_empty_bars and notes:
        last_tick = max(note['end_ticks'] for note in notes)
        for position in range(bar_map.position_measure(0), bar_map.position_measure(last_tick) + 1):
            if position in lines_by_measure:
                continue
            if bars and not bars[0] <= bar_map.display_for_position(position) <= bars[1]:
                continue
            start = bar_map.measure_start_tick(position)
            sustaining = sorted({note_name(note['note']) for note in notes
                                 if note['start_ticks'] < start < note['end_ticks']})
            label = bar_map.label_at(position, show_midi_bars)
            if sustaining:
                lines_by_measure[position] = ['{} [no onsets] sustaining: {}'.format(label, ', '.join(sustaining))]
            else:
                lines_by_measure[position] = ['{} [empty]'.format(label)]

    return [line for position in sorted(lines_by_measure) for line in lines_by_measure[position]]


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='Print the notes of a bar-aligned MIDI as text, one onset group per line. Does not modify the MIDI.',
    )
    parser.add_argument('input_midi', help='Bar-aligned MIDI to read.')
    parser.add_argument('--bars', type=parse_bars, help='Bar range such as 95-97, or one bar such as 96; '
                        'counted in display measures once --bar-offset or --midi-bar-one-tick is given.')
    parser.add_argument('-o', '--output', help='Write to this text file instead of printing.')
    parser.add_argument('--musicxml', help='MusicXML of the same passage; enables notation checks (read-only).')
    parser.add_argument('--bar-offset', type=int, default=0,
                        help='display measure = MIDI measure + this offset; labels, --bars and MusicXML use it.')
    parser.add_argument('--midi-bar-one-tick', type=int, default=0, metavar='TICK',
                        help='MIDI tick where display measure 1 starts (the video project\'s midi_bar_one_tick, '
                             'for example 3840 for two lead-in bars at 480 PPQ); lead-in bars then number 0 and below.')
    parser.add_argument('--snap-ticks', type=int, nargs='?', const=None, default=0, metavar='TICK',
                        help='count an onset that starts this many ticks before a measure line in the measure it '
                             'anticipates; without a value the default 1/16 beat (30 ticks at 480 PPQ) is used. '
                             'Off unless given.')
    parser.add_argument('--show-empty-bars', action='store_true',
                        help='also print a line for measures without onsets: "[no onsets] sustaining: ..." when '
                             'notes from earlier measures still sound, otherwise "[empty]".')
    parser.add_argument('--show-midi-bar-numbers', action='store_true',
                        help='show both numberings, for example "m20 (midi m22)".')
    parser.add_argument('--quality-json', metavar='PATH',
                        help='Write the structured per-measure review JSON (read-only).')
    parser.add_argument('--quality-markdown', metavar='PATH',
                        help='Write the human-readable per-measure review (read-only).')
    parser.add_argument('--top', type=int, default=15,
                        help='Measures in the Markdown priority list (default 15).')
    args = parser.parse_args(argv)

    try:
        lines = note_text_lines(args.input_midi, args.bars, bar_offset=args.bar_offset,
                                bar_one_tick=args.midi_bar_one_tick, snap_ticks=args.snap_ticks,
                                show_empty_bars=args.show_empty_bars,
                                show_midi_bars=args.show_midi_bar_numbers)
    except ValueError as error:
        parser.error(str(error))
    text = '\n'.join(lines) + '\n'
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as file:
            file.write(text)
        print('Writing note text: {}'.format(args.output))
    else:
        sys.stdout.write(text)

    if args.quality_json or args.quality_markdown:
        import measure_quality
        result = measure_quality.analyze(args.input_midi, args.musicxml, args.bar_offset,
                                         bar_one_tick=args.midi_bar_one_tick, snap_ticks=args.snap_ticks)
        if args.quality_json:
            measure_quality.write_json(result, args.quality_json)
            print('Writing quality JSON: {}'.format(args.quality_json))
        if args.quality_markdown:
            report = measure_quality.write_markdown(result, args.quality_markdown, args.top)
            with open(args.quality_markdown, 'w', encoding='utf-8') as file:
                file.write(report + '\n')
            print('Writing quality report: {}'.format(args.quality_markdown))
    return 0


if __name__ == '__main__':
    sys.exit(main())
