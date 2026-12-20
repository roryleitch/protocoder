#pragma once
#include <stdint.h> 
struct Sticker { const uint16_t width, height; const uint16_t* pixels; };
extern const Sticker stickers[];
extern const int stickerCount; 
enum mood {MOOD_AAA, MOOD_BEG_CHIBI, MOOD_BLEP, MOOD_BONK, MOOD_BOOP, MOOD_CONTEMPLATE, MOOD_CRY_BODY, MOOD_FLOP, MOOD_LONELY_AGAIN, MOOD_MATH, MOOD_PROCASTINATING, MOOD_SAD, MOOD_SLEEP};
