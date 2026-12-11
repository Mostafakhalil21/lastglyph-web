---
title: Building the enemy fleet in Blender
date: 2026-12-11
tag: Art
cover: shot2.jpg
summary: The enemy ships and the mothership aren't drawn by hand. They're built in Blender from simple shapes, and the same models fly on this website.
---
The enemy ships in Last Glyph, the mothership and the fighters all start as a few flat outlines. A script in Blender turns each outline into an armour plate, stacks the plates, adds engines, a cockpit and neon trim, and renders the result as the sprite you see in the game.

## Plates, trim and glow

A ship is built in layers: a dark frame underneath, armour plates on top, a crystal cockpit, and thin neon lines along the edges. The neon parts get their own glow pass, which is why the fleet shines against the dark galaxies.

## The same ships, in 3D

Because these ships are real 3D models, they don't have to stay flat. The fighter and the enemies flying at the top of this site are the very same models, exported from Blender and drawn live in your browser.
