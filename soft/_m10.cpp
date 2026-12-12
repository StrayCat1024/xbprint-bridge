#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "Mode10.h"

int main(int argc, char **argv)
{
    if (argc < 4) { fprintf(stderr, "usage: m10 width_px in.raw out.bin\n"); return 2; }
    int w = atoi(argv[1]);
    FILE *fi = fopen(argv[2], "rb");
    FILE *fo = fopen(argv[3], "wb");
    if (!fi || !fo) { perror("open"); return 2; }
    int rowbytes = w * 3;
    BYTE *row = (BYTE *)malloc(rowbytes);
    Mode10 m10((unsigned int)(w * 3));
    m10.myplane = COLORTYPE_COLOR;
    if (m10.constructor_error != NO_ERROR) { fprintf(stderr, "ctor err\n"); return 2; }
    RASTERDATA in, out;
    long nrows = 0;
    while (fread(row, 1, rowbytes, fi) == (size_t)rowbytes) {
        in.rastersize[COLORTYPE_COLOR] = rowbytes;
        in.rastersize[COLORTYPE_BLACK] = 0;
        in.rasterdata[COLORTYPE_COLOR] = row;
        in.rasterdata[COLORTYPE_BLACK] = NULL;
        m10.Process(&in);
        while (m10.NextOutputRaster(out)) {
            int n = out.rastersize[COLORTYPE_COLOR];
            fprintf(fo, "%d\n", n);
            if (n > 0) fwrite(out.rasterdata[COLORTYPE_COLOR], 1, n, fo);
        }
        nrows++;
    }
    fclose(fi); fclose(fo);
    fprintf(stderr, "rows=%ld\n", nrows);
    return 0;
}
