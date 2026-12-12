#include <cups/raster.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(int argc, char **argv)
{
    if (argc < 5) { fprintf(stderr, "usage: mkras W H dpi infile.raw > out.ras\n"); return 2; }
    int w = atoi(argv[1]), h = atoi(argv[2]), dpi = atoi(argv[3]);
    FILE *fi = fopen(argv[4], "rb");
    if (!fi) { perror("infile"); return 2; }
    cups_raster_t *r = cupsRasterOpen(fileno(stdout), CUPS_RASTER_WRITE);
    if (!r) { fprintf(stderr, "cupsRasterOpen failed\n"); return 2; }
    cups_page_header2_t hd;
    memset(&hd, 0, sizeof(hd));
    hd.cupsWidth = w;
    hd.cupsHeight = h;
    hd.cupsBitsPerColor = 8;
    hd.cupsBitsPerPixel = 24;
    hd.cupsBytesPerLine = w * 3;
    hd.cupsColorOrder = 0; /* chunked/interleaved */
    hd.cupsColorSpace = CUPS_CSPACE_SRGB;
    hd.cupsNumColors = 3;
    hd.cupsRowCount = 1;
    hd.cupsRowFeed = 1;
    hd.cupsRowStep = 0;
    hd.HWResolution[0] = dpi; hd.HWResolution[1] = dpi;
    hd.cupsPageSize[0] = w * 72.0 / dpi;
    hd.cupsPageSize[1] = h * 72.0 / dpi;
    hd.cupsImagingBBox[0] = 0;
    hd.cupsImagingBBox[1] = 0;
    hd.cupsImagingBBox[2] = hd.cupsPageSize[0];
    hd.cupsImagingBBox[3] = hd.cupsPageSize[1];
    hd.cupsInteger[0] = 0; hd.cupsInteger[1] = 0;
    hd.cupsInteger[2] = (unsigned)(w * 72.0 / dpi + 0.5);
    hd.cupsInteger[3] = (unsigned)(h * 72.0 / dpi + 0.5);
    hd.cupsInteger[4] = 0;
    if (!cupsRasterWriteHeader2(r, &hd)) { fprintf(stderr, "writeHeader failed\n"); return 2; }
    unsigned char *line = malloc(w * 3);
    for (int y = 0; y < h; y++) {
        if (fread(line, 1, w * 3, fi) != (size_t)(w * 3)) { fprintf(stderr, "short read row %d\n", y); return 2; }
        cupsRasterWritePixels(r, line, w * 3);
    }
    free(line);
    cupsRasterClose(r);
    fclose(fi);
    return 0;
}
