/**
 * POKÉDEX VGA - MS-DOS C Application
 * VGA Mode 13h Pokemon Database with Retro Graphics
 * 
 * Compatible with: Turbo C++ 3.0, Open Watcom, Borland C++
 * Target: MS-DOS (Real Mode)
 */

#include <dos.h>
#include <conio.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <alloc.h>

/* ============================================================================
   CONSTANTS AND DEFINITIONS
   ============================================================================ */

#define SCREEN_WIDTH  320
#define SCREEN_HEIGHT 200
#define SCREEN_SIZE   64000
#define VGA_MEMORY    0xA0000
#define PALETTE_PORT  0x3C9
#define PALETTE_REG   0x3C8
#define STATUS_PORT   0x3DA
#define SPEAKER_PORT  0x61
#define TIMER_PORT    0x43
#define TIMER_DATA    0x42

/* Color Palette Indices */
#define COL_BLACK      0
#define COL_WHITE      15
#define COL_RED        40
#define COL_GREEN      41
#define COL_BLUE       42
#define COL_YELLOW     43
#define COL_ORANGE     44
#define COL_GRAY       7
#define COL_DARK_GRAY  8
#define COL_LCD_BG     200
#define COL_LCD_TEXT   201

/* Pokemon Types */
#define TYPE_NORMAL   0
#define TYPE_FIRE     1
#define TYPE_WATER    2
#define TYPE_ELECTRIC 3
#define TYPE_GRASS    4
#define TYPE_ICE      5
#define TYPE_FIGHTING 6
#define TYPE_POISON   7
#define TYPE_GROUND   8
#define TYPE_FLYING   9
#define TYPE_PSYCHIC  10
#define TYPE_BUG      11
#define TYPE_ROCK     12
#define TYPE_GHOST    13
#define TYPE_DRAGON   14

/* Application States */
#define STATE_LIST    0
#define STATE_DETAIL  1
#define STATE_EXIT    2

/* ============================================================================
   DATA STRUCTURES
   ============================================================================ */

typedef struct {
    unsigned int id;
    char name[16];
    unsigned char type1;
    unsigned char type2;
    unsigned int hp;
    unsigned int attack;
    unsigned int defense;
    unsigned int speed;
    unsigned int special;
    const unsigned char* sprite;
    const char* description;
} Pokemon;

/* Bitmap Font Character (8x8) */
typedef struct {
    unsigned char data[8];
} CharData;

/* UI State */
typedef struct {
    int list_position;
    int detail_selection;
    int cursor_blink_timer;
    int scanline_offset;
    unsigned int vblank_counter;
    int current_state;
    int is_initialized;
} AppState;

/* ============================================================================
   GLOBAL VARIABLES
   ============================================================================ */

unsigned char* vga_buffer = NULL;
unsigned char* video_memory = (unsigned char*)VGA_MEMORY;
AppState app;

/* Bayer Dithering Matrix (4x4) */
const unsigned char bayer_matrix[4][4] = {
    { 0,  8,  2, 10},
    {12,  4, 14,  6},
    { 3, 11,  1,  9},
    {15,  7, 13,  5}
};

/* Type Names */
const char* type_names[] = {
    "NORMAL", "FIRE", "WATER", "ELECTRIC", "GRASS", "ICE",
    "FIGHTING", "POISON", "GROUND", "FLYING", "PSYCHIC",
    "BUG", "ROCK", "GHOST", "DRAGON"
};

/* Type Colors */
const unsigned char type_colors[] = {
    168, 184, 184, 214, 120, 155,
    180, 164, 184, 166, 214, 150,
    166, 150, 150
};

/* ============================================================================
   VGA GRAPHICS ENGINE
   ============================================================================ */

/**
 * Initialize VGA Mode 13h (320x200, 256 colors)
 */
void init_vga(void) {
    __asm {
        mov     ax, 0x0013
        int     0x10
    }
}

/**
 * Return to text mode
 */
void init_text_mode(void) {
    __asm {
        mov     ax, 0x0003
        int     0x10
    }
}

/**
 * Wait for vertical blank (prevents screen tearing)
 */
void wait_vsync(void) {
    while (inp(STATUS_PORT) & 0x08) {
        /* Wait for VSync to end */
    }
    while (!(inp(STATUS_PORT) & 0x08)) {
        /* Wait for VSync to start */
    }
}

/**
 * Set a single palette entry
 */
void set_palette_entry(unsigned char index, unsigned char r, unsigned char g, unsigned char b) {
    outp(PALETTE_REG, index);
    outp(PALETTE_PORT, r >> 2);  /* 6-bit to 8-bit conversion */
    outp(PALETTE_PORT, g >> 2);
    outp(PALETTE_PORT, b >> 2);
}

/**
 * Set up the complete 256-color palette
 */
void setup_palette(void) {
    unsigned int i;
    
    /* Black to White gradient */
    for (i = 0; i < 64; i++) {
        set_palette_entry(i, i, i, i);
    }
    
    /* Red ramp for UI */
    for (i = 0; i < 16; i++) {
        set_palette_entry(40 + i, i * 4, 0, 0);
    }
    
    /* Green ramp for success */
    for (i = 0; i < 16; i++) {
        set_palette_entry(56 + i, 0, i * 4, 0);
    }
    
    /* Blue ramp */
    for (i = 0; i < 16; i++) {
        set_palette_entry(72 + i, 0, 0, i * 4);
    }
    
    /* LCD Green palette */
    set_palette_entry(COL_LCD_BG, 155, 188, 15);
    set_palette_entry(COL_LCD_TEXT, 48, 98, 48);
    
    /* Grayscale for sprites */
    for (i = 0; i < 8; i++) {
        set_palette_entry(10 + i, i * 8 + 32, i * 8 + 32, i * 8 + 32);
    }
}

/**
 * Clear the video buffer with a color
 */
void clear_buffer(unsigned char color) {
    memset(vga_buffer, color, SCREEN_SIZE);
}

/**
 * Put a pixel in the buffer
 */
void put_pixel(int x, int y, unsigned char color) {
    if (x >= 0 && x < SCREEN_WIDTH && y >= 0 && y < SCREEN_HEIGHT) {
        vga_buffer[y * SCREEN_WIDTH + x] = color;
    }
}

/**
 * Draw a rectangle with dithering effect
 */
void draw_dither_rect(int x, int y, int w, int h, unsigned char color1, unsigned char color2, float threshold) {
    int i, j;
    unsigned char dither_value;
    
    for (j = 0; j < h; j++) {
        for (i = 0; i < w; i++) {
            dither_value = bayer_matrix[(y + j) % 4][(x + i) % 4] / 16.0;
            if (dither_value < threshold) {
                put_pixel(x + i, y + j, color1);
            } else {
                put_pixel(x + i, y + j, color2);
            }
        }
    }
}

/**
 * Draw a filled rectangle
 */
void draw_rect(int x, int y, int w, int h, unsigned char color) {
    int i, j;
    for (j = 0; j < h; j++) {
        for (i = 0; i < w; i++) {
            put_pixel(x + i, y + j, color);
        }
    }
}

/**
 * Draw a 3D bevelled border
 */
void draw_border(int x, int y, int w, int h, unsigned char color) {
    int i;
    
    /* Top and bottom highlights */
    for (i = 0; i < w; i++) {
        put_pixel(x + i, y, color + 2);           /* Highlight */
        put_pixel(x + i, y + h - 1, color);       /* Shadow */
    }
    
    /* Left and right highlights */
    for (i = 0; i < h; i++) {
        put_pixel(x, y + i, color + 2);           /* Highlight */
        put_pixel(x + w - 1, y + i, color);       /* Shadow */
    }
    
    /* Inner rectangle */
    draw_rect(x + 1, y + 1, w - 2, h - 2, color + 1);
}

/**
 * Draw scanlines for CRT effect
 */
void draw_scanlines(void) {
    int y;
    app.scanline_offset++;
    
    for (y = 0; y < SCREEN_HEIGHT; y += 2) {
        if ((y + app.scanline_offset) % 4 < 2) {
            memset(vga_buffer + y * SCREEN_WIDTH, 0, SCREEN_WIDTH);
        }
    }
}

/**
 * Flip the double buffer to video memory
 */
void buffer_flip(void) {
    wait_vsync();
    memcpy(video_memory, vga_buffer, SCREEN_SIZE);
}

/* ============================================================================
   SPRITE SYSTEM
   ============================================================================ */

/**
 * Draw a sprite with transparency
 * sprite_data format: width, height, followed by pixel data
 */
void draw_sprite(int x, int y, const unsigned char* sprite_data) {
    int sprite_width = sprite_data[0];
    int sprite_height = sprite_data[1];
    const unsigned char* pixels = sprite_data + 2;
    int i, j;
    
    for (j = 0; j < sprite_height; j++) {
        for (i = 0; i < sprite_width; i++) {
            unsigned char pixel = pixels[j * sprite_width + i];
            if (pixel != 0) {  /* Skip transparent pixels */
                put_pixel(x + i, y + j, pixel);
            }
        }
    }
}

/**
 * Draw a sprite scaled 2x (nearest neighbor)
 */
void draw_sprite_2x(int x, int y, const unsigned char* sprite_data) {
    int sprite_width = sprite_data[0];
    int sprite_height = sprite_data[1];
    const unsigned char* pixels = sprite_data + 2;
    int i, j;
    
    for (j = 0; j < sprite_height; j++) {
        for (i = 0; i < sprite_width; i++) {
            unsigned char pixel = pixels[j * sprite_width + i];
            if (pixel != 0) {
                put_pixel(x + i * 2, y + j * 2, pixel);
                put_pixel(x + i * 2 + 1, y + j * 2, pixel);
                put_pixel(x + i * 2, y + j * 2 + 1, pixel);
                put_pixel(x + i * 2 + 1, y + j * 2 + 1, pixel);
            }
        }
    }
}

/**
 * Draw a simple 8x8 pixel character
 */
void draw_char(int x, int y, unsigned char c, unsigned char color) {
    int row, col;
    const unsigned char* font_data;
    
    /* Simple 8x8 font (partial IBM VGA) */
    static const unsigned char font[256][8] = {
        /* Partial font data - would be full in production */
        [0x30] = {0x3C, 0x42, 0x42, 0x42, 0x42, 0x42, 0x3C, 0x00}, /* '0' */
        [0x31] = {0x18, 0x38, 0x18, 0x18, 0x18, 0x18, 0x7E, 0x00}, /* '1' */
        [0x32] = {0x3C, 0x42, 0x02, 0x0C, 0x30, 0x40, 0x7E, 0x00}, /* '2' */
        [0x33] = {0x3C, 0x42, 0x02, 0x1C, 0x02, 0x42, 0x3C, 0x00}, /* '3' */
        [0x34] = {0x04, 0x0C, 0x14, 0x24, 0x44, 0x7E, 0x04, 0x00}, /* '4' */
        [0x35] = {0x7E, 0x40, 0x7C, 0x02, 0x02, 0x42, 0x3C, 0x00}, /* '5' */
        [0x36] = {0x1C, 0x20, 0x40, 0x7C, 0x42, 0x42, 0x3C, 0x00}, /* '6' */
        [0x37] = {0x7E, 0x42, 0x04, 0x08, 0x10, 0x10, 0x10, 0x00}, /* '7' */
        [0x38] = {0x3C, 0x42, 0x42, 0x3C, 0x42, 0x42, 0x3C, 0x00}, /* '8' */
        [0x39] = {0x3C, 0x42, 0x42, 0x3E, 0x02, 0x04, 0x38, 0x00}, /* '9' */
        [0x41] = {0x18, 0x24, 0x42, 0x42, 0x7E, 0x42, 0x42, 0x00}, /* 'A' */
        [0x42] = {0x7C, 0x42, 0x42, 0x7C, 0x42, 0x42, 0x7C, 0x00}, /* 'B' */
        [0x43] = {0x3C, 0x42, 0x40, 0x40, 0x40, 0x42, 0x3C, 0x00}, /* 'C' */
        [0x44] = {0x7C, 0x42, 0x42, 0x42, 0x42, 0x42, 0x7C, 0x00}, /* 'D' */
        [0x45] = {0x7E, 0x40, 0x40, 0x7C, 0x40, 0x40, 0x7E, 0x00}, /* 'E' */
        [0x46] = {0x7E, 0x40, 0x40, 0x7C, 0x40, 0x40, 0x40, 0x00}, /* 'F' */
        [0x47] = {0x3C, 0x42, 0x40, 0x4E, 0x42, 0x42, 0x3C, 0x00}, /* 'G' */
        [0x48] = {0x42, 0x42, 0x42, 0x7E, 0x42, 0x42, 0x42, 0x00}, /* 'H' */
        [0x49] = {0x3C, 0x10, 0x10, 0x10, 0x10, 0x10, 0x3C, 0x00}, /* 'I' */
        [0x4A] = {0x1E, 0x08, 0x08, 0x08, 0x08, 0x48, 0x30, 0x00}, /* 'J' */
        [0x4B] = {0x42, 0x44, 0x48, 0x70, 0x48, 0x44, 0x42, 0x00}, /* 'K' */
        [0x4C] = {0x40, 0x40, 0x40, 0x40, 0x40, 0x40, 0x7E, 0x00}, /* 'L' */
        [0x4D] = {0x63, 0x55, 0x49, 0x41, 0x41, 0x41, 0x41, 0x00}, /* 'M' */
        [0x4E] = {0x63, 0x51, 0x49, 0x45, 0x43, 0x41, 0x40, 0x00}, /* 'N' */
        [0x4F] = {0x3C, 0x42, 0x42, 0x42, 0x42, 0x42, 0x3C, 0x00}, /* 'O' */
        [0x50] = {0x7C, 0x42, 0x42, 0x7C, 0x40, 0x40, 0x40, 0x00}, /* 'P' */
        [0x51] = {0x3C, 0x42, 0x42, 0x42, 0x4A, 0x44, 0x3A, 0x00}, /* 'Q' */
        [0x52] = {0x7C, 0x42, 0x42, 0x7C, 0x48, 0x44, 0x42, 0x00}, /* 'R' */
        [0x53] = {0x3C, 0x42, 0x40, 0x3C, 0x02, 0x42, 0x3C, 0x00}, /* 'S' */
        [0x54] = {0x7E, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x00}, /* 'T' */
        [0x55] = {0x42, 0x42, 0x42, 0x42, 0x42, 0x42, 0x3C, 0x00}, /* 'U' */
        [0x56] = {0x42, 0x42, 0x42, 0x42, 0x42, 0x24, 0x18, 0x00}, /* 'V' */
        [0x57] = {0x41, 0x41, 0x49, 0x49, 0x49, 0x36, 0x00, 0x00}, /* 'W' */
        [0x58] = {0x42, 0x42, 0x24, 0x18, 0x24, 0x42, 0x42, 0x00}, /* 'X' */
        [0x59] = {0x42, 0x42, 0x24, 0x18, 0x10, 0x10, 0x10, 0x00}, /* 'Y' */
        [0x5A] = {0x7E, 0x02, 0x04, 0x08, 0x10, 0x20, 0x7E, 0x00}, /* 'Z' */
    };
    
    font_data = font[(unsigned char)c];
    if (!font_data) return;
    
    for (row = 0; row < 8; row++) {
        for (col = 0; col < 8; col++) {
            if (font_data[row] & (1 << (7 - col))) {
                put_pixel(x + col, y + row, color);
            }
        }
    }
}

/**
 * Draw a string of text
 */
void draw_text(int x, int y, const char* str, unsigned char color) {
    int x_pos = x;
    while (*str) {
        if (*str == '\n') {
            y += 10;
            x_pos = x;
        } else {
            draw_char(x_pos, y, *str, color);
            x_pos += 8;
        }
        str++;
    }
}

/* ============================================================================
   SOUND SYSTEM (PC SPEAKER)
   ============================================================================ */

/**
 * Play a tone through the PC speaker
 */
void play_tone(unsigned int frequency, unsigned int duration_ms) {
    unsigned int count;
    unsigned int loops;
    
    if (frequency == 0) return;
    
    /* Calculate PIT count for desired frequency */
    count = 1193180L / frequency;
    
    /* Set PIT to square wave mode */
    outp(TIMER_PORT, 0xB6);
    outp(TIMER_DATA, count & 0xFF);
    outp(TIMER_DATA, (count >> 8) & 0xFF);
    
    /* Enable PC speaker */
    outp(SPEAKER_PORT, inp(SPEAKER_PORT) | 0x03);
    
    /* Wait for duration */
    loops = duration_ms / 10;
    while (loops--) {
        delay(10);
    }
    
    /* Disable PC speaker */
    outp(SPEAKER_PORT, inp(SPEAKER_PORT) & 0xFC);
}

/**
 * Play a short blip sound for UI navigation
 */
void sound_blip(void) {
    play_tone(880, 30);
}

/**
 * Play a select sound
 */
void sound_select(void) {
    play_tone(660, 50);
    play_tone(880, 80);
}

/**
 * Play a back/cancel sound
 */
void sound_back(void) {
    play_tone(440, 80);
}

/**
 * Play a startup sound
 */
void sound_startup(void) {
    delay(100);
    play_tone(523, 100);  /* C5 */
    play_tone(659, 100);  /* E5 */
    play_tone(784, 100);  /* G5 */
    play_tone(1047, 200); /* C6 */
}

/**
 * Play a victory/jingle sound
 */
void sound_victory(void) {
    play_tone(523, 80);
    play_tone(659, 80);
    play_tone(784, 80);
    play_tone(1047, 120);
}

/* ============================================================================
   POKEMON DATA
   ============================================================================ */

/* Simple 8x8 placeholder sprite data (width, height, pixels) */
#define SPRITE_SIZE 66  /* 2 bytes + 64 pixels for 8x8 sprite */
#define MAKE_SPRITE(w, h) (unsigned char[]){w, h, 0}

/* Placeholder sprites - in production these would be actual pixel data */
static const unsigned char sprite_bulbasaur[SPRITE_SIZE] = {
    8, 8,
    0, 5, 5, 5, 5, 5, 5, 0,
    5, 3, 3, 3, 3, 3, 3, 5,
    5, 3, 4, 4, 4, 4, 3, 5,
    5, 3, 4, 6, 6, 4, 3, 5,
    5, 3, 3, 3, 3, 3, 3, 5,
    0, 5, 3, 3, 3, 3, 5, 0,
    0, 0, 5, 5, 5, 5, 0, 0,
    0, 0, 2, 2, 2, 2, 0, 0
};

static const unsigned char sprite_charmander[SPRITE_SIZE] = {
    8, 8,
    0, 0, 5, 5, 5, 5, 0, 0,
    0, 5, 3, 3, 3, 3, 5, 0,
    5, 3, 6, 6, 3, 3, 3, 5,
    5, 3, 3, 3, 3, 3, 3, 5,
    5, 3, 4, 3, 3, 3, 3, 5,
    5, 3, 3, 3, 3, 3, 5, 0,
    0, 5, 5, 5, 5, 5, 0, 0,
    0, 0, 4, 4, 4, 0, 0, 0
};

static const unsigned char sprite_squirtle[SPRITE_SIZE] = {
    8, 8,
    0, 0, 5, 5, 5, 5, 0, 0,
    0, 5, 3, 3, 3, 3, 5, 0,
    5, 3, 3, 6, 6, 3, 3, 5,
    5, 3, 6, 6, 6, 6, 3, 5,
    5, 3, 3, 3, 3, 3, 3, 5,
    0, 5, 3, 3, 3, 3, 5, 0,
    0, 0, 5, 5, 5, 5, 0, 0,
    0, 2, 2, 0, 0, 2, 2, 0
};

static const unsigned char sprite_pikachu[SPRITE_SIZE] = {
    8, 8,
    0, 5, 5, 0, 0, 5, 5, 0,
    5, 3, 3, 5, 5, 3, 3, 5,
    5, 4, 4, 6, 6, 4, 4, 5,
    5, 3, 3, 3, 3, 3, 3, 5,
    5, 3, 6, 3, 3, 6, 3, 5,
    0, 5, 3, 3, 3, 3, 5, 0,
    0, 0, 5, 5, 5, 5, 0, 0,
    0, 0, 2, 2, 2, 2, 0, 0
};

/* Pokemon database - first 10 Pokemon for demo */
Pokemon pokedex[] = {
    {1,  "BULBASAUR",  TYPE_GRASS, TYPE_POISON, 45, 49, 49, 45, 65, sprite_bulbasaur, 
     "A strange seed was\nplanted on its back\nat birth."},
    {2,  "IVYSAUR",   TYPE_GRASS, TYPE_POISON, 60, 62, 63, 60, 80, sprite_bulbasaur,
     "The bulb on its back\ngrows as it matures."},
    {3,  "VENUSAUR",  TYPE_GRASS, TYPE_POISON, 80, 82, 83, 80, 100, sprite_bulbasaur,
     "The plant blooms when\nit is absorbing solar\nenergy."},
    {4,  "CHARMANDER",TYPE_FIRE,  TYPE_NORMAL, 39, 52, 43, 65, 50, sprite_charmander,
     "Obviously prefers hot\nplaces. When it rains,\nsteam is said to spout."},
    {5,  "CHARMELEON",TYPE_FIRE,  TYPE_NORMAL, 58, 64, 58, 80, 65, sprite_charmander,
     "When it swings its\nburning tail, it elevates\nthe temperature."},
    {6,  "CHARIZARD", TYPE_FIRE,  TYPE_FLYING, 78, 84, 78, 100, 85, sprite_charmander,
     "Spits fire that is hot\nenough to melt boulders."},
    {7,  "SQUIRTLE",  TYPE_WATER, TYPE_NORMAL, 44, 48, 65, 43, 50, sprite_squirtle,
     "After birth, its back\nswells and hardens into\na shell."},
    {8,  "WARTORTLE", TYPE_WATER, TYPE_NORMAL, 59, 63, 80, 58, 65, sprite_squirtle,
     "Often hides in water\nto stalk unwary prey."},
    {9,  "BLASTOISE", TYPE_WATER, TYPE_NORMAL, 79, 83, 100, 78, 85, sprite_squirtle,
     "A brutal Pokemon with\n pressurized water jets\non its shell."},
    {10, "PIKACHU",   TYPE_ELECTRIC, TYPE_NORMAL, 35, 55, 40, 90, 50, sprite_pikachu,
     "When several of these\nPokemon gather, their\nelectricity could\nbuild lightning."},
};

#define POKEMON_COUNT (sizeof(pokedex) / sizeof(Pokemon))

/* ============================================================================
   UI RENDERING FUNCTIONS
   ============================================================================ */

/**
 * Render the list view screen
 */
void render_list_view(void) {
    int i, y;
    int start_index = app.list_position / 10 * 10;
    int visible_count = (POKEMON_COUNT - start_index < 10) ? (POKEMON_COUNT - start_index) : 10;
    int scroll_pos;
    
    /* Clear background */
    clear_buffer(COL_LCD_BG);
    
    /* Draw main border */
    draw_border(10, 10, 300, 180, COL_GRAY);
    
    /* Draw title bar */
    draw_rect(14, 14, 292, 20, COL_RED);
    draw_text(20, 17, "NATIONAL POKEDEX", COL_WHITE);
    
    /* Draw list items */
    for (i = 0; i < visible_count; i++) {
        y = 40 + i * 14;
        
        /* Selection highlight */
        if ((app.list_position % 10) == i) {
            draw_rect(16, y - 2, 270, 12, COL_RED);
            draw_text(20, y, ">", COL_WHITE);
        } else {
            draw_text(20, y, " ", COL_LCD_TEXT);
        }
        
        /* Pokemon number and name */
        {
            char num_str[8];
            char disp_str[20];
            sprintf(num_str, "%03d", pokedex[start_index + i].id);
            sprintf(disp_str, "%s  %s", num_str, pokedex[start_index + i].name);
            draw_text(28, y, disp_str, (app.list_position % 10) == i ? COL_WHITE : COL_LCD_TEXT);
        }
        
        /* Type indicator */
        {
            char type_str[8];
            int type_x = 250;
            unsigned char type_color = type_colors[pokedex[start_index + i].type1];
            draw_rect(type_x, y - 2, 48, 10, type_color);
            sprintf(type_str, "%-7.7s", type_names[pokedex[start_index + i].type1]);
            draw_text(type_x + 2, y, type_str, COL_BLACK);
        }
    }
    
    /* Draw scrollbar */
    scroll_pos = (app.list_position * 150) / POKEMON_COUNT;
    draw_rect(288, 40, 8, 140, COL_DARK_GRAY);
    draw_rect(288, 40 + scroll_pos, 8, 14, COL_WHITE);
    
    /* Draw instructions */
    draw_text(20, 175, "[UP/DOWN] Select  [ENTER] Details  [ESC] Exit", COL_LCD_TEXT);
}

/**
 * Render the detail view screen
 */
void render_detail_view(void) {
    Pokemon* p = &pokedex[app.detail_selection];
    int y;
    char stat_str[32];
    
    /* Clear background */
    clear_buffer(COL_LCD_BG);
    
    /* Draw main border */
    draw_border(10, 10, 300, 180, COL_GRAY);
    
    /* Draw title bar */
    draw_rect(14, 14, 292, 20, COL_RED);
    {
        char title[32];
        sprintf(title, "#%03d %s", p->id, p->name);
        draw_text(20, 17, title, COL_WHITE);
    }
    
    /* Draw Pokemon sprite (scaled 2x) */
    draw_sprite_2x(30, 50, p->sprite);
    draw_border(26, 46, 36, 36, COL_GRAY);
    
    /* Draw types */
    {
        int type_x = 100;
        unsigned char type_color = type_colors[p->type1];
        draw_rect(type_x, 50, 80, 14, type_color);
        draw_text(type_x + 4, 53, type_names[p->type1], COL_BLACK);
        
        if (p->type2 != TYPE_NORMAL) {
            type_color = type_colors[p->type2];
            draw_rect(type_x + 85, 50, 80, 14, type_color);
            draw_text(type_x + 89, 53, type_names[p->type2], COL_BLACK);
        }
    }
    
    /* Draw stats section */
    y = 75;
    
    /* HP */
    draw_text(100, y, "HP", COL_LCD_TEXT);
    draw_rect(130, y, 150, 8, COL_DARK_GRAY);
    draw_rect(130, y, (p->hp * 150) / 255, 8, COL_GREEN);
    sprintf(stat_str, "%d", p->hp);
    draw_text(285, y, stat_str, COL_LCD_TEXT);
    y += 15;
    
    /* Attack */
    draw_text(100, y, "ATK", COL_LCD_TEXT);
    draw_rect(130, y, 150, 8, COL_DARK_GRAY);
    draw_rect(130, y, (p->attack * 150) / 255, 8, COL_RED);
    sprintf(stat_str, "%d", p->attack);
    draw_text(285, y, stat_str, COL_LCD_TEXT);
    y += 15;
    
    /* Defense */
    draw_text(100, y, "DEF", COL_LCD_TEXT);
    draw_rect(130, y, 150, 8, COL_DARK_GRAY);
    draw_rect(130, y, (p->defense * 150) / 255, 8, COL_BLUE);
    sprintf(stat_str, "%d", p->defense);
    draw_text(285, y, stat_str, COL_LCD_TEXT);
    y += 15;
    
    /* Speed */
    draw_text(100, y, "SPD", COL_LCD_TEXT);
    draw_rect(130, y, 150, 8, COL_DARK_GRAY);
    draw_rect(130, y, (p->speed * 150) / 255, 8, COL_YELLOW);
    sprintf(stat_str, "%d", p->speed);
    draw_text(285, y, stat_str, COL_LCD_TEXT);
    y += 15;
    
    /* Special */
    draw_text(100, y, "SPC", COL_LCD_TEXT);
    draw_rect(130, y, 150, 8, COL_DARK_GRAY);
    draw_rect(130, y, (p->special * 150) / 255, 8, COL_ORANGE);
    sprintf(stat_str, "%d", p->special);
    draw_text(285, y, stat_str, COL_LCD_TEXT);
    y += 15;
    
    /* Draw description */
    y = 125;
    {
        const char* desc = p->description;
        while (*desc) {
            if (*desc == '\n') {
                y += 10;
            } else {
                draw_text(30, y, desc, COL_LCD_TEXT);
                desc++;
                break;
            }
            desc++;
        }
        if (*desc) {
            y += 10;
            draw_text(30, y, desc, COL_LCD_TEXT);
        }
    }
    
    /* Draw navigation hint */
    draw_text(20, 175, "[LEFT/RIGHT] Prev/Next  [ESC] Back to List", COL_LCD_TEXT);
}

/**
 * Screen wipe transition effect
 */
void screen_wipe(int from_detail) {
    int i, j;
    int pattern = 0;
    
    for (i = 0; i < 320; i += 16) {
        for (j = 0; j < 200; j += 16) {
            if (pattern) {
                draw_rect(i, j, 16, 16, COL_BLACK);
            }
            pattern ^= 1;
        }
        pattern ^= 1;
        buffer_flip();
        delay(10);
    }
    
    clear_buffer(COL_BLACK);
    buffer_flip();
    delay(50);
}

/**
 * Color cycle animation for selection
 */
void cycle_colors(void) {
    static unsigned char color_offset = 0;
    unsigned int i;
    
    color_offset = (color_offset + 1) % 16;
    
    for (i = 0; i < 16; i++) {
        unsigned char r = (color_offset + i) % 16;
        set_palette_entry(100 + i, r * 4, 0, 0);
    }
}

/* ============================================================================
   INPUT HANDLING
   ============================================================================ */

/**
 * Handle keyboard input in list view
 */
void handle_list_input(void) {
    int key;
    
    if (!kbhit()) return;
    
    key = getch();
    
    if (key == 0) {  /* Extended key */
        key = getch() << 8;
    }
    
    switch (key) {
        case 0x4800:  /* Up arrow */
            if (app.list_position > 0) {
                app.list_position--;
                sound_blip();
            }
            break;
            
        case 0x5000:  /* Down arrow */
            if (app.list_position < POKEMON_COUNT - 1) {
                app.list_position++;
                sound_blip();
            }
            break;
            
        case 0x4D00:  /* Page Down */
            app.list_position = (app.list_position + 10 < POKEMON_COUNT) ? 
                               app.list_position + 10 : POKEMON_COUNT - 1;
            sound_blip();
            break;
            
        case 0x4900:  /* Page Up */
            app.list_position = (app.list_position >= 10) ? 
                               app.list_position - 10 : 0;
            sound_blip();
            break;
            
        case 0x1C0D:  /* Enter */
            app.detail_selection = app.list_position;
            screen_wipe(0);
            app.current_state = STATE_DETAIL;
            sound_select();
            break;
            
        case 0x011B:  /* ESC */
            sound_back();
            app.current_state = STATE_EXIT;
            break;
    }
}

/**
 * Handle keyboard input in detail view
 */
void handle_detail_input(void) {
    int key;
    
    if (!kbhit()) return;
    
    key = getch();
    
    if (key == 0) {  /* Extended key */
        key = getch() << 8;
    }
    
    switch (key) {
        case 0x4B00:  /* Left arrow */
            if (app.detail_selection > 0) {
                app.detail_selection--;
                sound_blip();
            }
            break;
            
        case 0x4D00:  /* Right arrow */
            if (app.detail_selection < POKEMON_COUNT - 1) {
                app.detail_selection++;
                sound_blip();
            }
            break;
            
        case 0x011B:  /* ESC */
            screen_wipe(1);
            app.list_position = app.detail_selection;
            app.current_state = STATE_LIST;
            sound_back();
            break;
    }
}

/* ============================================================================
   MAIN PROGRAM
   ============================================================================ */

int main(void) {
    /* Allocate double buffer */
    vga_buffer = (unsigned char*)malloc(SCREEN_SIZE);
    if (!vga_buffer) {
        printf("Error: Could not allocate video buffer\n");
        return 1;
    }
    
    /* Initialize application state */
    memset(&app, 0, sizeof(app));
    app.current_state = STATE_LIST;
    app.list_position = 0;
    app.detail_selection = 0;
    
    /* Initialize graphics */
    init_vga();
    setup_palette();
    
    /* Play startup sound */
    sound_startup();
    
    /* Main game loop */
    while (app.current_state != STATE_EXIT) {
        /* Handle input based on current state */
        if (app.current_state == STATE_LIST) {
            handle_list_input();
            render_list_view();
        } else if (app.current_state == STATE_DETAIL) {
            handle_detail_input();
            render_detail_view();
        }
        
        /* Draw CRT scanline effect */
        draw_scanlines();
        
        /* Cycle colors for animation */
        if (app.vblank_counter % 60 == 0) {
            cycle_colors();
        }
        
        /* Flip buffer to screen */
        buffer_flip();
        
        /* Increment frame counter */
        app.vblank_counter++;
        
        /* Limit frame rate to ~60 FPS */
        delay(16);
    }
    
    /* Cleanup */
    free(vga_buffer);
    init_text_mode();
    
    printf("Thanks for using the Pokedex!\n");
    return 0;
}
