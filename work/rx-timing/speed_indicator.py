"""Passive ASIX speed badge, GTK3 Wayland layer shell. No usbfs access."""
from pathlib import Path
import time, os, sys
BASE=Path('/sys/bus/usb/devices')
def read(p):
    try:return p.read_text().strip()
    except OSError:return ''
def sample(base=BASE):
    for port in ('2-1','1-1'):
        p=base/port
        speed=read(p/'speed')
        if speed and read(p/'idVendor')=='0b95' and read(p/'idProduct')=='1790':
            num=read(p/'devnum')
            if num and speed==read(p/'speed'):return port,num,speed
    return None
def duration(t):
    return '%02d:%02d.%d'%(int(t)//60,int(t)%60,int(t*10)%10)
def state(key):
    if key and key[2]=='5000':return 'ss','5000 Mbps','STOP  •  LEAVE STILL'
    if key and key[2]=='480':return 'hs','480 Mbps','USB 2  •  RETRY WHEN READY'
    return 'off','Waiting…','NO ASIX LINK'
def main():
    import gi
    gi.require_version('Gtk','3.0')
    gi.require_version('GtkLayerShell','0.1')
    from gi.repository import Gtk,Gdk,GLib,GtkLayerShell as layer
    assert layer.is_supported()
    win=Gtk.Window()
    layer.init_for_window(win)
    layer.set_namespace(win,'asix-speed')
    layer.set_layer(win,layer.Layer.OVERLAY)
    layer.set_keyboard_mode(win,layer.KeyboardMode.NONE)
    for e,v in [(layer.Edge.TOP,50),(layer.Edge.RIGHT,20)]:
        layer.set_anchor(win,e,True);layer.set_margin(win,e,v)
    layer.set_exclusive_zone(win,-1)
    css=Gtk.CssProvider()
    css.load_from_data(b"""
    window {background:transparent;}
    #badge {border-radius:15px; padding:14px 18px; border:2px solid rgba(255,255,255,.33);}
    .ss {background:#0de78d;} .hs {background:#ffbd59;} .off {background:#c8d3e2;}
    label,button {color:#091927;font-family:Sans;font-size:13px;font-weight:700;}
    #big {font-size:36px;font-weight:900;} #action {font-size:16px;font-weight:900;}
    #foot {font-family:monospace;font-size:12px;}
    button {background:transparent;border:none;box-shadow:none;padding:0;min-width:24px;min-height:20px;}
    button:hover {background:rgba(0,0,0,.13);}
    """)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=4);box.set_name('badge')
    win.add(box)
    bar=Gtk.Box();box.add(bar)
    bar.pack_start(Gtk.Label(label='AX88179A   /   USB LIVE'),False,False,0)
    close=Gtk.Button(label='×');close.connect('clicked',lambda *_:win.destroy())
    close.set_tooltip_text('Close indicator only');bar.pack_end(close,False,False,0)
    def label(name):
        l=Gtk.Label(xalign=0);l.set_name(name);box.add(l);return l
    big=label('big');act=label('action');foot=label('foot')
    box.set_size_request(310,-1)
    prev=False;start=updated=0;last_ss=None;hits=0
    def update():
        nonlocal prev,start,updated,last_ss,hits
        key=sample();now=time.monotonic()
        if key!=prev:
            if prev and prev[2]=='5000':last_ss=now-start
            prev=key;start=now;updated=0
            mode,rate,msg=state(key)
            if mode=='ss':hits+=1
            style=box.get_style_context()
            for k in ('ss','hs','off'):style.remove_class(k)
            style.add_class(mode);big.set_text(rate);act.set_text(msg)
            print(round(now,3),mode,rate,hits,flush=True)
        if now-updated>=.1:
            suffix=('SS hits %d'%hits if not last_ss or (key and key[2]=='5000') else 'last SS '+duration(last_ss))
            foot.set_text(duration(now-start)+'   /   '+suffix);updated=now
        return True
    update();win.connect('destroy',Gtk.main_quit);win.show_all()
    GLib.timeout_add(15,update);Gtk.main()
if __name__=='__main__':main()
