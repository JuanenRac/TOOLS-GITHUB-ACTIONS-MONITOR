# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Outgoing requests that cannot be turned against the local network (SSRF).

An outgoing notification goes to an address that comes from the configuration. Unless `notify.allow_private_targets` is true, a destination is refused when its host is, or RESOLVES to,
a loopback, private (RFC 1918, fc00::/7), link-local (169.254.0.0/16 with the cloud metadata address 169.254.169.254, fe80::/10), shared (100.64.0.0/10), multicast, unspecified or
reserved address. The check is made on the address the connection really uses (the name is resolved once and the socket is opened to that address), so a name that changes its answer
between the check and the connection (DNS rebinding) and every redirect (each hop is a new connection) go through the same rule.

Proxies: the proxy variables of the environment (http_proxy, https_proxy...) are NOT used (an explicit empty ProxyHandler), because a proxy would make the check judge the address of the
proxy and not the one of the destination, and a proxy that answers with a redirect could send the request to the local network. Only with the setting `network.use_proxy` (off by
default) the proxies of the environment are used, and then the destination (and the target of every redirect) is checked BEFORE anything is sent to the proxy.

The proxy is a FRONTIER OF TRUST. With a proxy the monitor judges the name it resolves itself, but the proxy resolves the name again on its own and connects: the address the proxy reaches is
decided by the proxy, not by this check (the name cannot be replaced by the address without breaking the check of the certificate of the destination). So the check before the proxy is a
first filter, not a guarantee; the guarantee has to come from the proxy (a managed one that refuses loopback, private, link-local and metadata destinations). Turn `network.use_proxy` on only
behind such a proxy.
"""
import http.client
import ipaddress
import socket
import ssl
import urllib.error
import urllib.parse
import urllib.request

SHARED = ipaddress.ip_network("100.64.0.0/10")
SITE_LOCAL = ipaddress.ip_network("fec0::/10")      # IPv6 site-local: deprecated, but still routed on some internal networks


class Refused(OSError):
    """The destination is a private address and `notify.allow_private_targets` is off."""


def blocked_ip(value):
    """True for an address that must not be reached from a public-facing notifier. Accepts text or an ipaddress object; IPv4-mapped IPv6 addresses are judged as their IPv4 address."""
    try:
        ip = ipaddress.ip_address(str(value).strip("[]").split("%")[0])
    except ValueError:
        return True
    if ip.version == 6 and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    if ip.version == 6 and ip.sixtofour is not None and blocked_ip(ip.sixtofour):
        return True
    return bool(ip.is_loopback or ip.is_private or ip.is_link_local or ip.is_multicast or ip.is_unspecified or ip.is_reserved or (ip.version == 4 and ip in SHARED) or (ip.version == 6 and ip in SITE_LOCAL))


def resolve(host, port=443, resolver=None):
    """The distinct IP addresses of `host` (an address literal is returned as it is). Raises OSError when nothing resolves."""
    try:
        return [str(ipaddress.ip_address(host.strip("[]")))]
    except ValueError:
        pass
    found = []
    for item in (resolver or socket.getaddrinfo)(host, port, type=socket.SOCK_STREAM):
        address = item[4][0]
        if address not in found:
            found.append(address)
    if not found:
        raise OSError("unresolved")
    return found


def check_host(host, port=443, allow_private=False, resolver=None):
    """The address to connect to, or raises Refused. Every address the name resolves to must be allowed (a name that mixes a public and a private answer is refused)."""
    addresses = resolve(host, port, resolver)
    if not allow_private and any(blocked_ip(a) for a in addresses):
        raise Refused("private_target")
    return addresses[0]


def only_private(url, resolver=None):
    """True when every address of the host of `url` is of this computer or of a private network: the only places a secret may go without TLS. False when it cannot be known."""
    try:
        parts = urllib.parse.urlsplit(url)
        return bool(parts.hostname) and all(blocked_ip(a) for a in resolve(parts.hostname, parts.port or 80, resolver))
    except (OSError, ValueError):
        return False


def literal_private(url):
    """True when the address of `url` is written as localhost or as an IP of this computer or of a private network: what a name resolves to can change between two looks."""
    import ipaddress
    try:
        host = (urllib.parse.urlsplit(url).hostname or "").lower()
        return host == "localhost" or blocked_ip(str(ipaddress.ip_address(host)))
    except ValueError:
        return False


def _connect(connection, allow_private, resolver):
    ip = check_host(connection.host, connection.port, allow_private, resolver)
    return socket.create_connection((ip, connection.port), connection.timeout, connection.source_address)


def tls_context():
    """The context of an outgoing HTTPS connection: certificate and name checked, nothing older than TLS 1.2 whatever the Python or the system would still allow."""
    context = ssl.create_default_context()
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    return context


def _handlers(allow_private, resolver, use_proxy=False):
    class Plain(http.client.HTTPConnection):
        def connect(self):
            self.sock = _connect(self, allow_private, resolver)

    class Secure(http.client.HTTPSConnection):
        def connect(self):
            sock = _connect(self, allow_private, resolver)      # with a proxy this is the socket to the proxy
            name = self.host
            if getattr(self, "_tunnel_host", None):      # through a proxy: CONNECT host:port first (the destination was judged by CheckedProxy), the TLS goes over that tunnel
                self.sock = sock
                try:
                    self._tunnel()
                except BaseException:
                    self.close()
                    raise
                sock = self.sock
                name = self._tunnel_host
            self.sock = tls_context().wrap_socket(sock, server_hostname=name)      # the certificate is checked against the NAME, the socket goes to the checked address

    class HttpHandler(urllib.request.HTTPHandler):
        def http_open(self, req):
            return self.do_open(Plain, req)

    class HttpsHandler(urllib.request.HTTPSHandler):
        def https_open(self, req):
            return self.do_open(Secure, req)
    if not use_proxy:
        return [urllib.request.ProxyHandler({}), HttpHandler(), HttpsHandler()]      # no proxy at all, whatever the environment says

    class CheckedProxy(urllib.request.ProxyHandler):
        """The proxies of the environment, but the destination is judged before the proxy gets the request (and so is every redirect, which comes back through here)."""

        def proxy_open(self, req, proxy, type):      # noqa: A002 - the name of urllib's own method
            parts = urllib.parse.urlsplit(req.full_url)
            if not parts.hostname:
                raise Refused("private_target")
            check_host(parts.hostname, parts.port or (443 if parts.scheme == "https" else 80), allow_private, resolver)
            return super().proxy_open(req, proxy, type)
    # the socket to the proxy itself is not judged (a company proxy is usually on the private network); the destination was judged above
    return [CheckedProxy(), _handlers(True, resolver)[1], _handlers(True, resolver)[2]]


def open_url(request, timeout=8, allow_private=False, resolver=None, use_proxy=False, follow_redirects=True):
    """urllib's urlopen with the rule above on every connection (the first one and every redirect). A refused destination raises Refused (an OSError). With `follow_redirects=False` a redirect is an
    answer (an HTTPError with its code): use it when the request carries a secret in a header, which urllib would send on to the new address."""
    extra = [] if follow_redirects else [NoRedirect()]
    return urllib.request.build_opener(*extra, *_handlers(allow_private, resolver, use_proxy)).open(request, timeout=timeout)


def opener_for(allow_private=False, resolver=None, use_proxy=False, follow_redirects=True):
    """A function with the shape of urlopen(request, timeout=...) that applies the rule."""
    return lambda request, timeout=8: open_url(request, timeout, allow_private, resolver, use_proxy, follow_redirects)


def _is_loopback_host(url):
    host = (urllib.parse.urlsplit(url).hostname or "").lower()
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect is an answer, not something to follow: a header with a secret must not be sent on to another address."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def local_open(request, timeout=8, follow_redirects=True):
    """urlopen for the calls to this computer (the monitor, the receiver of a hook): a request to 127.0.0.1 / localhost never goes through a proxy of the environment (a proxy would
    receive the access token and the data of the monitor, or could not reach the address at all). Any other address is opened as urlopen does. With `follow_redirects=False` a redirect
    is not followed (it ends as an HTTPError with its code)."""
    url = request if isinstance(request, str) else request.full_url
    handlers = ([urllib.request.ProxyHandler({})] if _is_loopback_host(url) else []) + ([] if follow_redirects else [NoRedirect()])
    if not handlers:
        return urllib.request.urlopen(request, timeout=timeout)
    return urllib.request.build_opener(*handlers).open(request, timeout=timeout)


def open_plain(request, timeout=8, use_proxy=False, allow_private=True):
    """A call that carries a secret in its headers (the key of a provider of AI): a redirect is NOT followed (the key would go on to another address) and the proxies of the environment are not
    used unless `use_proxy` (`network.use_proxy`). A call to this computer never goes through a proxy. A redirect ends as an HTTPError with its code."""
    if _is_loopback_host(request.full_url if not isinstance(request, str) else request):
        return local_open(request, timeout=timeout, follow_redirects=False)
    return urllib.request.build_opener(NoRedirect(), *_handlers(allow_private, None, use_proxy)).open(request, timeout=timeout)


def reason_of(error):
    """Short stable reason for a failed send: private_target when the rule refused it, else failed."""
    cause = error.reason if isinstance(error, urllib.error.URLError) else error
    return "private_target" if isinstance(cause, Refused) else "failed"
