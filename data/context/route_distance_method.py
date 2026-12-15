import math, csv, sys
# 12 Dec 2026 fix: coastal waypoints added (Muscat, Masirah, Hallaniyat, Mirbat, Diamond Point, Galle, Beruwala)
# so that no leg crosses land; checked with a 1 km land mask.
R_NM = 3440.065
def gc(a, b):
    (la1, lo1), (la2, lo2) = [tuple(map(math.radians, p)) for p in (a, b)]
    d = 2*math.asin(math.sqrt(math.sin((la2-la1)/2)**2 + math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2))
    return d*R_NM
P = {
 'P1 Gulf of Oman approach (24.50N 58.50E)': (24.50, 58.50),
 'P2 Arabian Sea (20.00N 62.00E)': (20.00, 62.00),
 'H1 holding area (21.50N 61.00E)': (21.50, 61.00),  # outside both JWLA-032 areas on 1 Mar 2026
 'Jebel Ali': (25.02, 55.03), 'Khor Fakkan': (25.36, 56.37), 'Fujairah': (25.17, 56.37),
 'Sohar': (24.50, 56.63), 'Duqm': (19.66, 57.73), 'Salalah': (16.94, 54.01),
 'Colombo': (6.95, 79.83), 'Nhava Sheva': (18.95, 72.93), 'Mundra': (22.74, 69.71), 'Singapore': (1.25, 103.80),
}
W = {  # route waypoints
 'Ras al Hadd off': (22.70, 60.00), 'Ras Madrakah off': (18.85, 57.95),
 'Hormuz E': (25.90, 56.90), 'Hormuz TSS N': (26.55, 56.55), 'Hormuz TSS W': (26.45, 56.05), 'Gulf W': (25.70, 55.40),
 'Muscat off': (23.80, 58.70), 'Masirah SE off': (20.10, 59.00), 'Hallaniyat S off': (17.25, 55.90), 'Mirbat off': (16.80, 54.80),
 'Diamond Pt off': (5.40, 97.70), 'Galle off': (5.95, 80.15), 'Beruwala off': (6.45, 79.90),
 'Dondra Hd off': (5.75, 80.60), 'Cape Comorin off': (7.70, 77.50), 'Pulau We off': (6.10, 95.30), 'Malacca N': (4.00, 98.70), 'One Fathom Bank': (2.85, 100.95), 'Singapore W': (1.20, 103.50),
}
HORMUZ = ['Hormuz E', 'Hormuz TSS N', 'Hormuz TSS W', 'Gulf W']
def path(pts):
    c = [P.get(x) or W[x] for x in pts]
    return sum(gc(c[i], c[i+1]) for i in range(len(c)-1))

# JWC listed areas in force on 1 Mar 2026 (JWLA-032): the Gulf and the Gulf of Oman west of the line from
# Oman's limit off Ras al Hadd (22 42.5N 59 54.5E) to the Iran-Pakistan border (25 10.5N 61 37.5E), and the UAE
# (so Jebel Ali, Khor Fakkan and Fujairah). Oman was listed only for Musandam.
LINE_A = (22 + 42.5/60, 59 + 54.5/60)
LINE_B = (25 + 10.5/60, 61 + 37.5/60)
UAE_PORTS = {'Jebel Ali', 'Khor Fakkan', 'Fujairah'}
def in_gulf_area(lat, lon):
    # Conservative: ignores JWLA-032's exclusion of waters within 12 nm of an unlisted coast.
    cross = (LINE_B[0]-LINE_A[0])*(lon-LINE_A[1]) - (LINE_B[1]-LINE_A[1])*(lat-LINE_A[0])
    return cross < 0 and lat > 22.3 and lon > 47
def interp(a, b, f):
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    d = 2*math.asin(math.sqrt(math.sin((la2-la1)/2)**2 + math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2))
    if d == 0:
        return a
    A, B = math.sin((1-f)*d)/math.sin(d), math.sin(f*d)/math.sin(d)
    x = A*math.cos(la1)*math.cos(lo1) + B*math.cos(la2)*math.cos(lo2)
    y = A*math.cos(la1)*math.sin(lo1) + B*math.cos(la2)*math.sin(lo2)
    z = A*math.sin(la1) + B*math.sin(la2)
    return (math.degrees(math.atan2(z, math.hypot(x, y))), math.degrees(math.atan2(y, x)))
def enters_listed(pts):
    if any(x in UAE_PORTS for x in pts):
        return 'yes'
    c = [P.get(x) or W[x] for x in pts]
    for i in range(len(c)-1):
        for k in range(201):
            if in_gulf_area(*interp(c[i], c[i+1], k/200)):
                return 'yes'
    return 'no'
R = [
 # (from, to, via-list, note)
 ('P1', 'Jebel Ali', HORMUZ, 'through the Strait of Hormuz'),
 ('P1', 'Khor Fakkan', [], 'outside the strait'),
 ('P1', 'Fujairah', [], 'outside the strait'),
 ('P1', 'Sohar', [], 'outside the strait'),
 ('P1', 'Duqm', ['Ras al Hadd off', 'Masirah SE off'], 'outside the strait'),
 ('P1', 'Salalah', ['Ras al Hadd off', 'Masirah SE off', 'Ras Madrakah off', 'Hallaniyat S off', 'Mirbat off'], 'outside the strait'),
 ('P1', 'Colombo', ['Ras al Hadd off', 'Cape Comorin off'], 'turn back east'),
 ('P1', 'Nhava Sheva', ['Ras al Hadd off'], 'turn back east'),
 ('P1', 'Mundra', ['Ras al Hadd off'], 'turn back east'),
 ('P2', 'Jebel Ali', ['Ras al Hadd off'] + HORMUZ, 'through the Strait of Hormuz'),
 ('P2', 'Khor Fakkan', ['Ras al Hadd off'], 'outside the strait'),
 ('P2', 'Fujairah', ['Ras al Hadd off'], 'outside the strait'),
 ('P2', 'Sohar', ['Ras al Hadd off', 'Muscat off'], 'outside the strait'),
 ('P2', 'Duqm', [], 'outside the strait'),
 ('P2', 'Salalah', ['Hallaniyat S off', 'Mirbat off'], 'outside the strait'),
 ('P2', 'Colombo', ['Cape Comorin off'], 'turn back east'),
 ('P2', 'Nhava Sheva', [], 'turn back east'),
 ('P2', 'Mundra', [], 'turn back east'),
 ('Khor Fakkan', 'Jebel Ali', ['Hormuz E', 'Hormuz TSS N', 'Hormuz TSS W', 'Gulf W'], 'reference: through the strait'),
 ('Colombo', 'Jebel Ali', ['Cape Comorin off', 'Ras al Hadd off'] + HORMUZ, 'reference: normal Asia leg'),
 ('Nhava Sheva', 'Jebel Ali', ['Ras al Hadd off'] + HORMUZ, 'reference: normal India leg'),
 ('Colombo', 'Salalah', ['Cape Comorin off'], 'reference'),
 ('Singapore', 'Colombo', ['Singapore W', 'One Fathom Bank', 'Malacca N', 'Diamond Pt off', 'Pulau We off', 'Dondra Hd off', 'Galle off', 'Beruwala off'], 'reference: Asia origin to Colombo'),
 ('P1', 'H1', ['Ras al Hadd off'], 'move to holding area'),
 ('P2', 'H1', [], 'move to holding area'),
 ('H1', 'Jebel Ali', ['Ras al Hadd off'] + HORMUZ, 'from holding: through the Strait of Hormuz'),
 ('H1', 'Khor Fakkan', ['Ras al Hadd off'], 'from holding: outside the strait'),
 ('H1', 'Fujairah', ['Ras al Hadd off'], 'from holding: outside the strait'),
 ('H1', 'Sohar', ['Ras al Hadd off', 'Muscat off'], 'from holding: outside the strait'),
 ('H1', 'Duqm', ['Masirah SE off'], 'from holding: outside the strait'),
 ('H1', 'Salalah', ['Masirah SE off', 'Ras Madrakah off', 'Hallaniyat S off', 'Mirbat off'], 'from holding: outside the strait'),
 ('H1', 'Mundra', [], 'from holding: turn back east'),
 ('H1', 'Nhava Sheva', [], 'from holding: turn back east'),
 ('H1', 'Colombo', ['Cape Comorin off'], 'from holding: turn back east'),
]
full = {'P1': 'P1 Gulf of Oman approach (24.50N 58.50E)', 'P2': 'P2 Arabian Sea (20.00N 62.00E)', 'H1': 'H1 holding area (21.50N 61.00E)'}
w = csv.writer(sys.stdout)
w.writerow(['from', 'to', 'route', 'via_waypoints', 'distance_nm_estimate', 'days_at_14kn', 'days_at_18kn', 'enters_listed_area_1mar'])
for f, t, via, note in R:
    ff = full.get(f, f)
    tt = full.get(t, t)
    d = path([ff] + via + [tt])
    w.writerow([ff, tt, note, '; '.join(via) or 'direct', round(d), round(d/14/24, 1), round(d/18/24, 1), enters_listed([ff] + via + [tt])])
