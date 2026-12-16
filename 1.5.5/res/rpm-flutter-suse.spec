Name:       foxxdesk
Version:    1.5.5
Release:    0
Summary:    FoxxDesk remote desktop and support client
License:    AGPL-3.0-only
URL:        https://desk.foxxs.site
Vendor:     MGN Systems <mateus@mguimaraesn.dev>
Requires:   gtk3 libxcb1 libXfixes3 alsa-utils libXtst6 libva2 gstreamer-plugins-base gstreamer-plugin-pipewire
Recommends: libayatana-appindicator3-1 xdotool libdrm.so.2()(64bit) libEGL.so.1()(64bit) libGLESv2.so.2()(64bit)
Provides:   libdesktop_drop_plugin.so()(64bit), libdesktop_multi_window_plugin.so()(64bit), libfile_selector_linux_plugin.so()(64bit), libflutter_custom_cursor_plugin.so()(64bit), libflutter_linux_gtk.so()(64bit), libscreen_retriever_plugin.so()(64bit), libtray_manager_plugin.so()(64bit), liburl_launcher_linux_plugin.so()(64bit), libwindow_manager_plugin.so()(64bit), libwindow_size_plugin.so()(64bit), libtexture_rgba_renderer_plugin.so()(64bit)
# libdrmtap is dlopen-ed by the root service only when DRM capture is on, and falls back if it cannot
# load, so its own dependencies (newer glibc, EGL, libdrm) must not become requirements of the package.
%global __requires_exclude_from ^/usr/lib/foxxdesk/.*$
%global __provides_exclude_from ^/usr/lib/foxxdesk/.*$

# https://docs.fedoraproject.org/en-US/packaging-guidelines/Scriptlets/

%description
FoxxDesk is an open-source remote desktop client based on RustDesk.

%prep
# we have no source, so nothing here

%build
# we have no source, so nothing here

# %global __python %{__python3}

%install

mkdir -p "%{buildroot}/usr/share/foxxdesk" && cp -r ${HBB}/flutter/build/linux/x64/release/bundle/* -t "%{buildroot}/usr/share/foxxdesk"
mkdir -p "%{buildroot}/usr/bin"
install -Dm 644 $HBB/res/foxxdesk.service -t "%{buildroot}/usr/share/foxxdesk/files"
install -Dm 644 $HBB/res/foxxdesk.desktop -t "%{buildroot}/usr/share/foxxdesk/files"
install -Dm 644 $HBB/res/foxxdesk-link.desktop -t "%{buildroot}/usr/share/foxxdesk/files"
install -Dm 644 $HBB/res/128x128@2x.png "%{buildroot}/usr/share/icons/hicolor/256x256/apps/foxxdesk.png"
install -Dm 644 $HBB/res/scalable.svg "%{buildroot}/usr/share/icons/hicolor/scalable/apps/foxxdesk.svg"
mkdir -p "%{buildroot}/usr/lib/foxxdesk"
so=$(find "${DRMTAP_PREBUILT_DIR:-${HBB}/third_party/libdrmtap/build-pkg}" -maxdepth 1 -type f -name 'libdrmtap.so.0.*' 2>/dev/null || true)
if [ -n "$so" ]; then install -Dm 755 "$so" -t "%{buildroot}/usr/lib/foxxdesk"; ln -s "$(basename "$so")" "%{buildroot}/usr/lib/foxxdesk/libdrmtap.so.0"; fi

%files
/usr/share/foxxdesk/*
/usr/lib/foxxdesk
/usr/share/foxxdesk/files/foxxdesk.service
/usr/share/icons/hicolor/256x256/apps/foxxdesk.png
/usr/share/icons/hicolor/scalable/apps/foxxdesk.svg
/usr/share/foxxdesk/files/foxxdesk.desktop
/usr/share/foxxdesk/files/foxxdesk-link.desktop

%changelog
# let's skip this for now

%pre
# can do something for centos7
case "$1" in
  1)
    # for install
  ;;
  2)
    # for upgrade
    systemctl stop foxxdesk || true
  ;;
esac

%post
cp /usr/share/foxxdesk/files/foxxdesk.service /etc/systemd/system/foxxdesk.service
cp /usr/share/foxxdesk/files/foxxdesk.desktop /usr/share/applications/
cp /usr/share/foxxdesk/files/foxxdesk-link.desktop /usr/share/applications/
ln -sf /usr/share/foxxdesk/foxxdesk /usr/bin/foxxdesk
systemctl daemon-reload
systemctl enable foxxdesk
systemctl start foxxdesk
update-desktop-database

%preun
case "$1" in
  0)
    # for uninstall
    systemctl stop foxxdesk || true
    systemctl disable foxxdesk || true
    rm /etc/systemd/system/foxxdesk.service || true
  ;;
  1)
    # for upgrade
  ;;
esac

%postun
case "$1" in
  0)
    # for uninstall
    rm /usr/bin/foxxdesk || true
    rmdir /usr/lib/foxxdesk || true
    rmdir /usr/local/foxxdesk || true
    rmdir /usr/share/foxxdesk || true
    rm /usr/share/applications/foxxdesk.desktop || true
    rm /usr/share/applications/foxxdesk-link.desktop || true
    update-desktop-database
  ;;
  1)
    # for upgrade
    rmdir /usr/lib/foxxdesk || true
    rmdir /usr/local/foxxdesk || true
  ;;
esac
