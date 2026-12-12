# YouTube upload package — GestureSense

## Video file

`video/GestureSense_FinalProject_11561322A.mp4`

- 1920 × 1080, 30 fps, H.264 (yuv420p), AAC 48 kHz stereo
- 3:05.96, 14.4 MB
- Silent presentation with burned-in captions and a calm electronic music bed
- Captions file: `video/captions.srt`
- Thumbnail: `video/thumbnail.png` (1280 × 720)

## Title

GestureSense — Classical OpenCV Hand Gesture Recognition | Computer Vision Final Project

## Description

GestureSense recognises six static hand gestures — Fist, Point, Peace, Three,
Four and Open Palm — using only classical OpenCV operations. There is no
MediaPipe, no Haar cascade and no pretrained neural network.

The pipeline combines YCrCb/HSV skin segmentation, morphology, largest-contour
extraction, a distance transform for palm geometry, arc-length radial profiling
for fingertips, convexity defects for finger valleys, a deterministic fusion
rule and a 21-frame majority vote. It runs at about 72 fps at 960 × 720 on a
laptop CPU.

Results on a 60-second guided webcam recording:
• 97.3% of all labelled frames correct
• 100% of stable frames correct (897/897)
• All errors occur inside the 0.7-second temporal-filter settling window

Chapters
0:00 Introduction
0:13 Problem and goal
0:27 Six gestures
0:38 Processing pipeline
0:53 Skin segmentation
1:04 Palm, fingertips and valleys
1:19 Counting and temporal vote
1:33 Live webcam demo
2:19 Results
2:31 Applications
2:43 Limitations and future work
2:56 Closing

Author: Nicholas Joe Sumantri
Student ID: 11561322A
Course: Computer Vision, I-Shou University
Report and source code: [add repository / report link]

Built with Python 3.14, OpenCV 5.0, NumPy, Manim Community 0.22 and ffmpeg.
The background music was synthesised locally from sine partials; no external
audio samples are used.

## Tags

computer vision, opencv, hand gesture recognition, image processing, python,
convexity defects, convex hull, distance transform, skin segmentation,
majority vote, manim, final project, I-Shou University, 11561322A

## Upload settings

- Category: Science & Technology
- Language: English
- Visibility: Public (or Unlisted for submission)
- Audience: Not made for kids
- Captions: upload `captions.srt` (English)
- Thumbnail: `thumbnail.png`
- Playlist: Computer Vision Final Project
- Comments: on

## Short description (if a shorter field is needed)

Six static hand gestures recognised with classical OpenCV: skin segmentation,
palm geometry, fingertip peaks, convexity defects and temporal voting. No
MediaPipe, no pretrained models. 97.3% of labelled frames correct; 100% after
the 0.7-second vote settles. Computer Vision final project by Nicholas Joe
Sumantri (11561322A), I-Shou University.
