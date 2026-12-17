# Structural intervention controls

Columns are the stroke, junction, counter and component controls. Every arm is shown, including rejections. Triplets show 14, 18 and 24 px. [Protocol](../../../INTERVENTION_TRACE.md) · [Design](design.json) · [Matched comparisons](matched.json).

- [bow](bow-trace.json) in column 0, source to A
- [taper](taper-trace.json) in column 0, source to B
- [attached](attached-trace.json) in column 0, split to C
- [overlaid](overlaid-trace.json) in column 0, split to D
- [extend](extend-trace.json) in column 1, source to A
- [remove](remove-trace.json) in column 1, source to B
- [relocate](relocate-trace.json) in column 1, source to C
- [reconnect](reconnect-trace.json) in column 1, source to D
- [open](open-trace.json) in column 2, source to A
- [close](close-trace.json) in column 2, A to B
- [divide](divide-trace.json) in column 2, source to C
- [delete_arc](delete_arc-trace.json) in column 2, source to D
- [spacing](spacing-trace.json) in column 3, C to A
- [nonaffine](nonaffine-trace.json) in column 3, C to B
- [bridge](bridge-trace.json) in column 3, C to source
- [sever](sever-trace.json) in column 3, C to D

Blue is the transformed source and orange the target. The first chart compares each intervention with its matched reference. The final witness chart compares rivals. Offsets are indexed from zero.

![controls](controls.png)

![generated-axes](generated-axes.png)

![raw-controls](raw-controls.png)

![minimized-controls](minimized-controls.png)

## source

![source filled](source-filled.png)

![source raw](source-raw.png)

![source minimized](source-minimized.png)

## split

![split filled](split-filled.png)

![split raw](split-raw.png)

![split minimized](split-minimized.png)

## shift

![shift filled](shift-filled.png)

![shift raw](shift-raw.png)

![shift minimized](shift-minimized.png)

## transpose

![transpose filled](transpose-filled.png)

![transpose raw](transpose-raw.png)

![transpose minimized](transpose-minimized.png)

## micro

![micro filled](micro-filled.png)

![micro raw](micro-raw.png)

![micro minimized](micro-minimized.png)

## decoration

![decoration filled](decoration-filled.png)

![decoration raw](decoration-raw.png)

![decoration minimized](decoration-minimized.png)

## A

![A filled](A-filled.png)

![A raw](A-raw.png)

![A minimized](A-minimized.png)

## B

![B filled](B-filled.png)

![B raw](B-raw.png)

![B minimized](B-minimized.png)
