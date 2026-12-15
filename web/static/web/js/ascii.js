import {figures} from "./figures.js?v=avance2-ascii-2";

// Cada módulo tiene un mosaico de caracteres. El contorno de Personas procede de la referencia del proyecto.
const motifs = {
  history: String.raw`        .-============-.
     .='       |        '=.
   .'          |           '.
  /            |             \
 :             |              :
 |             +=====         |
 :                            :
  \                          /
   '.                      .'
     '=._              _.='
         '============'`,
  credentials: String.raw` .----------------------------------.
 |                                  |
 |==================================|
 |==================================|
 |                                  |
 |    +-----+           )))         |
 |    |--+--|         )  )))        |
 |    +-----+           )))         |
 |                                  |
 |    ....  ....  ....  ....        |
 '----------------------------------'`,
  invitations: String.raw` .----------------------------------.
 |\                                /|
 |  '\                          /'  |
 |     '\                    /'     |
 |        '\              /'        |
 |          .-\        /-.          |
 |       .-'    '----'    '-.       |
 |    .-'                    '-.    |
 | .-'                          '-. |
 '----------------------------------'`,
  people: String.raw`         :******:             :+*+**:             .+*****:              .+++:.
       .O*.    .*o.         +O+.   .*O+         .o*:    .*O:          *o+:..:*O*
       O+        :o        .#.        #.        **        .#         o*        oo
       oo       .oo        .O.       .#.        +O        :#         oo        *O
        +o*:  :oO:          :o*:   :oO:          +O+:   :oo.          *o:    :oo.
       :****  *oo:          :**O. .O**.         .+*oo  :Oo+.          .*O*  *O*
    .+O*.       .*O*:    .*O*.       :oo+.    +Oo:        :oo:     .*O*..    .+Oo:
 :+oo+.+*.      ::..+Oo*o*. .:       :. :oo**o+..::      .+..+oo++oo: .         .*O*.
+O::*oo+#.      o+*o**#..+oo*#       #*oo:oo.:oo***      :O*o*:#o:.+ooO+      *#oo+:*OO
+ooo.  .O       o:  .oo*O+  .O       O. .+O*O*.  :o       O  .oo:oo+. o:      +* .+O*.O:
       :O       *+          :O       o+          +o       #.   ..     #.      :*    :+:
       *o       +*          +o       **          o+       O:         .#       :O
       O+   :.  :o          o+   .   **          #.  .:   o*         :O       .O
       #:  O*O   O          #.  #O*  +o         .#  .#o+  +*         +*  +OO.  #.
      .#  .# O.  O.        .#  .#.#  :#         :o  **.#  :o         *+  O:+o  o+
     .+O  ** **  **        **  ** #:  #.        o+  #. O: .#         o:  #  #  +O
   .O+::  #. :O  .+*o.  .O*+. .#. **  :+**   :O*+  :#  **  **oo   :o*o. +o  O: .o*o:
   .*****o+   ***+++*.  .******+  .*+++++*.  :******:  .o*****o   *o****o:  +****+*o`,
  housing: String.raw`                         ____
                 /\     |: :|             __________________
                /  \____|___|____        /_________________/|
               / /\ \::::::::::::\       |  _    _    _    | |
              / /  \ \::::::::::::\      | |_|  |_|  |_|   | |
             /_/____\_\____________\     |-----------------| |
              |  __  |   __   __  |      |  _    _    _    | |
              | |  | |  |__| |__| |      | |_|  |_|  |_|   | |
              | | o| |            |      |        __       | |
          ____|_|__|_|____________|______|_______|  |______|/____`,
  sites: String.raw`                  +------------------+------------+
                 /  .   .   .   .   /  o  o  o   /|
                /   .   .   .   .  /  o  o  o   / :
               +------------------+-----+------/  .
              /  / / / / / / /   /     /      /
             /  / / / / / / /   /     /      +
            +------------------+     /      /|
           /  .   .   .   .   /     /      / :
          /  .   .   .   .   /     /      /  .
         +------------------+-----+------+`,
  accessPoints: String.raw`           ____                                            ____
          /___/|    /\    /\    /\    /\    /\    /\      /___/|
          |   ||    ||    ||    ||    ||    ||    ||      |   ||
          |   |+====++====++====++====++====++====++======+   ||
          |   ||    ||    ||    ||    ||    ||    ||      |[o]||
          |   ||    ||    ||    ||    ||    ||    ||      |:::||
          |   ||    ||    ||    ||    ||    ||    ||      |   ||
          |   |+====++====++====++====++====++====++======+   ||
          |   ||    ||    ||    ||    ||    ||    ||      |   ||
       ___|___|/____||____||____||____||____||____||______|___|/___`,
};

export function setAsciiBackground(stage, module) {
  const figure = stage.querySelector(".module-figure pre");
  const drawing = figures[module] || motifs[module];
  if (figure.textContent !== drawing) {
    const lines = drawing.split("\n");
    figure.style.setProperty("--figure-columns", Math.max(...lines.map(line => line.length)));
    figure.style.setProperty("--figure-lines", lines.length);
    figure.textContent = drawing;
  }
  const art = (motifs[module] || motifs.accessPoints).split("\n");
  const tileWidth = Math.max(...art.map(line => line.length)) + 6;
  const layer = stage.querySelector(".ascii-pattern");
  const columns = Math.ceil(stage.offsetWidth / 6) + tileWidth * 2;
  const rows = Math.ceil(stage.offsetHeight / 11) + 2;
  const tileHeight = art.length + 4;
  const text = [];
  for (let row = 0; row < rows; row++) {
    const offset = Math.floor(row / tileHeight) % 2 ? Math.floor(tileWidth / 2) : 0;
    const line = (art[row % tileHeight] || "").padEnd(tileWidth);
    text.push(line.repeat(Math.ceil((columns + offset) / tileWidth)).slice(offset, offset + columns));
  }
  layer.style.setProperty("--ascii-step", tileWidth + "ch");
  layer.style.setProperty("--ascii-duration", (tileWidth * 0.42) + "s");
  layer.textContent = text.join("\n");
}
