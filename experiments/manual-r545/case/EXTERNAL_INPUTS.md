# External comparator input

Git publication omits the existing Noto Sans comparator binary. For case-renderer reproduction, copy `audit_work/inputs/fonts/NotoSans-Regular.ttf` from the supplied R545 validation archive to `case/inputs/fonts/NotoSans-Regular.ttf` inside this experiment, or to the main `inputs/fonts/NotoSans-Regular.ttf` lookup location.

Required SHA256: `89c3c497f618fdaa0b2d1e98fef93582f28c71debd2c4a8cdf41f190ced2909d`. The renderer verifies this digest. The retained notice is `case/inputs/notices/fonts-noto-core-copyright.txt`.

This is an unchanged external Latin comparison and punctuation-fixture input. No candidate production font was created. Case README references to a bundled Noto input describe the development archive; this Git packaging note makes it an external required input. Existing geometry, protocols and numerical results remain unchanged.

Automatic approval review rejected uploading the complete comparator font binary, interpreting it as outside the instruction against packaging a production font. The binary was omitted rather than retrying or bypassing that rejection. Its source, exact digest and license notice remain available for reproduction.
