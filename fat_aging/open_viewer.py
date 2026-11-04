#!/usr/bin/env python3
"""Open one masked-video hdf5 (or a DTC_viewer sample dir's metadata.hdf5 link) in the Tierpsy MW viewer.
Run with the `tierpsy` env and DISPLAY set:  python open_viewer.py <file.hdf5 | sample_dir>
The viewer finds metadata_featuresN.hdf5 next to the video file by itself. One process per file."""
import os, sys
from PyQt5.QtWidgets import QApplication
from tierpsy.gui.MWTrackerViewer import MWTrackerViewer_GUI

path = sys.argv[1]
if path.endswith("featuresN.hdf5") or path.endswith("skeletonNN.hdf5"):
    RESULTS = os.path.abspath(path)   # DT_C results file: the patched viewer finds the source mp4 itself
    path = None
elif os.path.isdir(path):
    path = os.path.join(path, "metadata.hdf5")
app = QApplication(sys.argv[:1])
win = MWTrackerViewer_GUI(argv=sys.argv[:1])
if path is None:
    win.newSkelFileEvent(RESULTS)
else:
    win.updateVideoFile(os.path.abspath(path))
win.show()
sys.exit(app.exec_())
