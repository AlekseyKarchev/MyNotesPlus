/* Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE. */
/* The left side of the desktop page is two parts: the folder tree (sideTree.js) and the color (sideColor.js). */
import { drawTree, initTree } from './sideTree.js';
import { drawColor, initColor } from './sideColor.js';

export function drawSide() {
  drawTree();
  drawColor();
}

export function initSide() {
  initTree();
  initColor();
}
