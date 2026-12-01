import math
# Irish Grid (TM65, EPSG:29902) -> WGS84, via inverse Transverse Mercator on
# Airy Modified 1849 then a 7-parameter Helmert shift (OSI/EPSG TM65->WGS84).
A, B = 6377340.189, 6356034.447
F0, LAT0, LON0, E0, N0 = 1.000035, math.radians(53.5), math.radians(-8), 200000, 250000
def tm_inverse(E, N):
    e2 = 1 - B*B/(A*A); n = (A-B)/(A+B)
    def M(phi):
        return B*F0*((1+n+1.25*n**2+1.25*n**3)*(phi-LAT0)
            -(3*n+3*n**2+21/8*n**3)*math.sin(phi-LAT0)*math.cos(phi+LAT0)
            +(15/8*n**2+15/8*n**3)*math.sin(2*(phi-LAT0))*math.cos(2*(phi+LAT0))
            -35/24*n**3*math.sin(3*(phi-LAT0))*math.cos(3*(phi+LAT0)))
    phi = LAT0 + (N-N0)/(A*F0)
    while abs(N-N0-M(phi)) >= 1e-5: phi += (N-N0-M(phi))/(A*F0)
    s = math.sin(phi); nu = A*F0/math.sqrt(1-e2*s*s); rho = A*F0*(1-e2)/(1-e2*s*s)**1.5
    eta2 = nu/rho-1; t = math.tan(phi); sec = 1/math.cos(phi); dE = E-E0
    VII = t/(2*rho*nu); VIII = t/(24*rho*nu**3)*(5+3*t*t+eta2-9*t*t*eta2); IX = t/(720*rho*nu**5)*(61+90*t*t+45*t**4)
    X = sec/nu; XI = sec/(6*nu**3)*(nu/rho+2*t*t); XII = sec/(120*nu**5)*(5+28*t*t+24*t**4); XIIA = sec/(5040*nu**7)*(61+662*t*t+1320*t**4+720*t**6)
    lat = phi - VII*dE**2 + VIII*dE**4 - IX*dE**6
    lon = LON0 + X*dE - XI*dE**3 + XII*dE**5 - XIIA*dE**7
    return lat, lon
def to_cart(lat, lon, a, b):
    e2 = 1-b*b/(a*a); nu = a/math.sqrt(1-e2*math.sin(lat)**2)
    return (nu*math.cos(lat)*math.cos(lon), nu*math.cos(lat)*math.sin(lon), nu*(1-e2)*math.sin(lat))
def from_cart(x, y, z, a, b):
    e2 = 1-b*b/(a*a); p = math.hypot(x, y); lat = math.atan2(z, p*(1-e2))
    for _ in range(10):
        nu = a/math.sqrt(1-e2*math.sin(lat)**2); lat = math.atan2(z+e2*nu*math.sin(lat), p)
    return lat, math.atan2(y, x)
T = (482.5, -130.6, 564.6); R = (-1.042, -0.214, -0.631); S = 8.15
def helmert(x, y, z, sign):
    rx, ry, rz = (sign*math.radians(r/3600) for r in R); s = 1+S*1e-6
    return (T[0]+s*(x - rz*y + ry*z), T[1]+s*(rz*x + y - rx*z), T[2]+s*(-ry*x + rx*y + z))
def ig_to_wgs84(E, N, sign=1):
    lat, lon = tm_inverse(E, N)
    x, y, z = helmert(*to_cart(lat, lon, A, B), sign)
    lat, lon = from_cart(x, y, z, 6378137.0, 6356752.314245)
    return math.degrees(lat), math.degrees(lon)
