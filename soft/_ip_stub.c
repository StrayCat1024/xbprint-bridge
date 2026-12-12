#include <cups/raster.h>
typedef unsigned char BYTE;
typedef struct _image_processor_handle image_processor_t;
typedef int IMAGE_PROCESSOR_ERROR;
#ifdef __cplusplus
extern "C" {
#endif
image_processor_t* imageProcessorCreate(void){return (image_processor_t*)1;}
void imageProcessorDestroy(image_processor_t*p){(void)p;}
IMAGE_PROCESSOR_ERROR imageProcessorStartPage(image_processor_t*p, cups_page_header2_t*h){(void)p;(void)h;return 0;}
IMAGE_PROCESSOR_ERROR imageProcessorProcessLine(image_processor_t*p, BYTE*b, unsigned n){(void)p;(void)b;(void)n;return 0;}
IMAGE_PROCESSOR_ERROR imageProcessorEndPage(image_processor_t*p){(void)p;return 0;}
#ifdef __cplusplus
}
#endif
