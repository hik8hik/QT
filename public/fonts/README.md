# Self-hosted Arabic fonts

Drop `.woff2` files here to enable the corresponding fonts in the Film
Studio's font dropdown. The `@font-face` rules are declared in
`app/globals.css`.

Expected filenames:

| File                                       | Font family                        |
|--------------------------------------------|------------------------------------|
| `UthmanicHafs.woff2`                       | `'UthmanicHafs'`                   |
| `KFGQPC-Hafs-Uthmanic-Script.woff2`        | `'KFGQPC HAFS Uthmanic Script'`    |
| `IndoPakNastaleeq.woff2`                   | `'IndoPak Nastaleeq'`              |
| `QCFV2.woff2`                              | `'QCF V2'`                         |

If a font file isn't present, the browser falls back to the specified serif
fallback — the layout will not break.
