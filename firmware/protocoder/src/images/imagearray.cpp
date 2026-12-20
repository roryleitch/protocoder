#include "imagearray.h"
#include "aaa.h"
#include "beg_chibi.h"
#include "blep.h"
#include "bonk.h"
#include "boop.h"
#include "contemplate.h"
#include "cry_body.h"
#include "flop.h"
#include "lonely_again.h"
#include "math.h"
#include "procastinating.h"
#include "sad.h"
#include "sleep.h"


const Sticker stickers[] = {
    {aaa_width, aaa_height, aaa_pixels},
    {beg_chibi_width, beg_chibi_height, beg_chibi_pixels},
    {blep_width, blep_height, blep_pixels},
    {bonk_width, bonk_height, bonk_pixels},
    {boop_width, boop_height, boop_pixels},
    {contemplate_width, contemplate_height, contemplate_pixels},
    {cry_body_width, cry_body_height, cry_body_pixels},
    {flop_width, flop_height, flop_pixels},
    {lonely_again_width, lonely_again_height, lonely_again_pixels},
    {math_width, math_height, math_pixels},
    {procastinating_width, procastinating_height, procastinating_pixels},
    {sad_width, sad_height, sad_pixels},
    {sleep_width, sleep_height, sleep_pixels}
  };
const int stickerCount = sizeof(stickers) / sizeof(stickers[0]);
