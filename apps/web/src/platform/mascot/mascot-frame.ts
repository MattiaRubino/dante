/** Model units. The cat is `MASCOT_HEIGHT` tall; the frame leaves room for its
 * tail, its shadows and a tilted view. */
export const MASCOT_HEIGHT = 5.4;
export const MASCOT_FRAME_HEIGHT = 8;
export const MASCOT_FRAME_WIDTH = 9;
/** Distance from the bottom of the frame to the ground the paws stand on. */
export const MASCOT_FRAME_GROUND = 1.4;
/** Height the camera looks at, so that the ground lands where stated above. */
export const MASCOT_VIEW_CENTER = MASCOT_FRAME_HEIGHT / 2 - MASCOT_FRAME_GROUND;
