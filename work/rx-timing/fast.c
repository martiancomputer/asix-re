// Only outbound transaction allowed: USB_DC, bank zero, 0x241c, 0 or 1.
#define _GNU_SOURCE
#include <stdint.h>
#include <linux/usbdevice_fs.h>
#include <sys/ioctl.h>
#include <time.h>
#include <unistd.h>
#include <errno.h>
#include <endian.h>

typedef struct {int64_t start,end;uint32_t value;int rc;} Sample;
static int64_t ns(void) {
    struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t);
    return t.tv_sec*1000000000LL+t.tv_nsec;
}
static int ctrl(int fd,struct usbdevfs_ctrltransfer *c) {
    int rc=ioctl(fd,USBDEVFS_CONTROL,c);
    return rc==4?0:rc<0?-errno:-EIO;
}
int read_reg(int fd, int bank,int reg,uint32_t *val) {
    uint32_t v=0;
    struct usbdevfs_ctrltransfer x={0xc0,0x81,reg,bank,4,500,&v};
    int rc=ctrl(fd,&x); *val=le32toh(v);return rc;
}
int gate(int fd,uint32_t value) {
    if(value>1)return -EINVAL;
    uint32_t v=htole32(value);
    struct usbdevfs_ctrltransfer x={0x40,0x81,0x241c,0,4,500,&v};
    return ctrl(fd,&x);
}
int capture(int fd,Sample *buf,int max,int reassert) {
    uint32_t v=0;
    struct usbdevfs_ctrltransfer x={0xc0,0x81,0x2534,0,4,500,&v};
    if(max<2)return -EINVAL;
    buf[0].start=ns();
    int rc=reassert?gate(fd,1):0;
    int64_t t0=ns();
    buf[0].end=t0;buf[0].rc=rc;
    if(rc)return rc;
    int n=1;
    while(n<max) {
        int64_t t=ns();
        if(t-t0>=100000000)break;
        rc=ctrl(fd,&x);
        int64_t end=ns();
        buf[n++]=(Sample){t-t0,end-t0,le32toh(v),rc};
        if(rc)break;
    }
    return n;
}
