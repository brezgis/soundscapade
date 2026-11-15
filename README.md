# Soundscapade

A soundscape escapade: a full-screen, slowly drifting window onto strange real sounds — Saturn's radio, seals trilling under Arctic ice, a café in Greenland, the oldest recorded human voice, cold-war numbers stations, the Wow! signal, and open microphones somewhere in the world right now.

It opens straight onto a random channel and a random sound. Click anywhere for sound (browsers won't play audio before you do), then just leave it running.

## Channels

| | | |
|---|---|---|
| **Above** | Earth's chorus from the Van Allen Probes ("Earthsong"); Mars wind, the Ingenuity helicopter, a dust devil and a meteoroid impact; Juno passing Ganymede; Saturn's auroral radio and lightning; Huygens falling through Titan's haze; Voyager 1 in interstellar plasma; the Perseus black hole | real NASA images, climbing with the gaps between worlds to scale |
| **Below** | a reef, orcas, a humpback, bearded seals, a blue whale, a singing iceberg, an iceberg breaking up, the Upsweep, the Bloop | layered underwater panorama, descending, with fish, turtles, seals and real deep-sea jellies drifting through |
| **Wild** | gibbons, howler monkeys, a bellbird, a lyrebird, elk bugling, spadefoot toads, loons, higurashi, a nightingale, coyotes | one continuous panorama, sunrise to moonlight and round again, with the animals themselves on the nearer layers and birds and bats crossing |
| **Cities** | Venice at dawn, cafés in Istanbul and Greenland, Cairo's market, Marrakech, Hong Kong harbour, the Seoul subway, the Moscow metro | one continuous dream-panorama: through an arch in St Mark's into a tea house, out into the souk, down into the metro and up into the Arctic |
| **Signals** | the Wow! signal, aurora natural radio, the Tōhoku earthquake, the Buzzer, the Gong, Cherry Ripe, the German lady | one continuous night of listening posts, with the signal itself drawn in: a live spectrogram, a seismograph trace, the 6EQUJ5 printout, numbers surfacing |
| **Now** | live Locus Sonus open microphones from Kyoto and Jeju to Crete, the Alps, Marseille, Amsterdam, Brussels, the English fens, Bristol, New York, Florida, California and Chile | the real Earth as it is this minute: NASA's Blue Marble with the true day/night line and city lights on the dark side, turning to the microphone |

(A seventh channel, **Voices**, with the oldest recorded voices, is in the code but switched off with `hidden: true` in `js/channels.js`.)

Every caption is quoted from a real source (NASA, NOAA, the National Park Service, the BBC catalogue, the recordists' notes, Wikipedia) and says whose words and whose recording it is.

Keys: `1`–`6` channels · `→` or `n` next sound · `↑`/`↓` neighbouring channel · `m` mute. The row of dots above the channel names is the channel's sounds in order; click one to go there. Beside each place name a small live globe shows where on Earth the recording was made.

## Run it

Static site, no build step:

```sh
python3 -m http.server 8000
# open http://localhost:8000/
```

## How it works

- **Sound** (`js/audio.js`): each channel has a synthesized noise bed (thin air, deep water, wind) under real recordings that cycle with cross-fades. Short clips recur with silences between them, like calls in the distance, so nothing sounds looped. Live streams are metered and auto-levelled, and skipped if offline or sending dead air. Everything feeds one analyser that the visuals listen to.
- **Panoramas** (`js/panorama.js`): one image panel per sound, in strip order, cross-faded at feathered seams. The camera creeps across the current panel and glides to the next one when the sound changes — sideways, up or down depending on the channel. In front of each picture stand transparent cut-out layers (`art.layers`), usually two: a sharp middle-distance one (a trunk with a bird on it, a street lamp, hanging lanterns) and a close one along the bottom edge (leaves, a tea glass, a desk), blurred as depth of field. Nearer layers slide faster, and the camera sways a little and leans toward the pointer, so the layers keep moving over each other. Mist, light shafts, particles, fireflies and creatures are drawn between the layers: fish and jellies in Below, birds and bats (with wingbeats) on land, tinted and blurred by distance.
- **The globe** (`js/globe.js`): a small WebGL shader that lights NASA's Blue Marble from where the Sun actually is right now, with Black Marble city lights on the night side, clouds, sea glint and atmosphere. The Now channel draws it large; the caption draws it small, turned to the recording's coordinates. Without WebGL, Now falls back to a globe of dots (`js/land.js`).
- **Procedural scenes** (`js/scenes.js`) for channels without a panorama, including the Signals waterfall.
- **Catalogue** (`js/channels.js`): every track, caption, source and credit.
- **Art pipeline** (`art/tools/`): `manifest.py` holds the scene prompts, `run.py` generates background and foreground layers, `prep.py` turns them into WebP. Wild, Cities and Signals are continuous: `chains.py` describes each strip and `run_chains.py` outpaints every panel from the edge of the one before (the last one from both neighbours, closing the loop), then `prep_chains.py` checks and repairs the seams. `layers.py` generates every panel's depth layers, with the panel's own picture attached as a reference so the light matches. `sprites.py` generates the Below swimmers and the land channels' fliers; `matte.py` lifts real NOAA deep-sea photographs off their water into translucent sprites.

The Wow! signal has no recording — Big Ear only printed numbers — so it's sonified here from Jerry Ehman's published intensities (`6EQUJ5`, one value every 12 s) as a 1420.4556 Hz tone, the signal's frequency scaled down a million times. The Tōhoku earthquake is IU.MAJO seismometer data from EarthScope, sped up 400×.

## Credits and licences

The **code** is MIT (see `LICENSE`). The sounds, images and quoted texts belong to their creators:

- **NASA / JPL-Caltech / University of Iowa** — Mars (including Ingenuity's fourth flight, NASA/JPL-Caltech/LANL/CNES/CNRS/ISAE-Supaéro, with a frame of Perseverance's Mastcam-Z video, NASA/JPL-Caltech/ASU/MSSS), Saturn, Jupiter (Juno), Voyager and Van Allen Probes sounds and images; Voyager Golden Record. Public domain.
- **ESA / NASA / JPL / University of Arizona** — the Huygens descent sound (a laboratory reconstruction from the probe's acoustic sensor, ESA's "Sounds of an alien world") and the view of Titan from 10 km (PIA08113).
- **NASA Earth Observatory** — the globe: Blue Marble Next Generation (Reto Stöckli, NASA GSFC), Black Marble 2016 (Joshua Stevens, using Suomi NPP VIIRS data from Miguel Román, NASA GSFC) and the Blue Marble cloud map (Reto Stöckli, Robert Simmon).
- **NASA Chandra X-ray Center** — Perseus cluster sonification (NASA/CXC/SAO; K. Arcand, SYSTEM Sounds) and image (NASA/CXC/GSFC).
- **Kalleheikki Kannisto** — enhanced Juno image of Ganymede, CC BY.
- **NOAA PMEL Acoustics Program** — icebergs, the Bloop, the Upsweep, a blue whale, damselfish. U.S. government work.
- **National Park Service** — humpback, orcas, spadefoot toads, elk, coyotes; NPS & MSU Acoustic Atlas — loons. Public domain.
- **Wikimedia Commons** contributors — gibbons, howler monkeys, bellbird, lyrebird, nightingale, higurashi, bearded seals (Max Eastley), Marrakech, Seoul subway, the historical voices, Yoruba whistling, Tuvan singing, the numbers stations, archival photographs. Public domain, CC0, CC BY or CC BY-SA as credited in each caption.
- **BBC Sound Effects archive** — the Istanbul, Greenland, Venice, Cairo, Hong Kong and Moscow recordings, under the RemArc licence: **personal, educational and research use only**.
- **Stephen P. McGreevy**, via the University of Iowa — VLF natural radio. Licence not stated.
- **Locus Sonus** — live open-microphone streams.
- Caption texts quote the sources named in each caption, including Wikipedia (CC BY-SA) and Priyom.org (CC BY-NC-SA).
- **NOAA Ocean Exploration** — the deep-sea jellies drifting through Below: *Atolla wyvillei* (Operation Deep Scope 2004), *Colobonema sericeum* and a ctenophore (CC BY-SA 2.0, via NOAA Ocean Explorer's Flickr), *Beroe abyssicola* and a physonect siphonophore (public domain), credited in the captions.
- **Photographs** of the Tuva steppe and others in Voices come from Wikimedia Commons contributors under CC BY / CC BY-SA, credited in each caption.
- Other panorama scenes, the depth layers, the birds and bats and the other swimmers are AI-generated images.

If you're a rights-holder and would like a credit corrected or something removed, please open an issue.
