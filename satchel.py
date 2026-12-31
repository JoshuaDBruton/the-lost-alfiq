"""Fit the installed Tamriel_Data robe pouch to the Alfiq's left flank."""
from math import cos, sin, pi
from struct import pack, unpack_from, iter_unpack


def build(robe):
    # Tri Chest 5 shares a texture between the pouch and the human belt.
    # Read the 4.0.0.2 geometry only, leaving the robe and skin data behind.
    texture = b'pc_fcot_rg_uc_pouch.dds'
    start = robe.index(b'Tri Chest 5')
    end = robe.index(b'NiSkinInstance', start)
    if not robe.startswith(b'NetImmerse File Format, Version 4.0.0.2\n') or texture not in robe[start:end]:
        raise ValueError('Unsupported Tamriel_Data robe')
    prop = robe.index(b'NiTexturingProperty', start)-4
    data = robe.index(b'NiTriShapeData', prop)
    # Output blocks: root, shape, texturing property, texture, material, data.
    properties = bytearray(robe[prop:data-4])
    texture_ref = len(b'NiTexturingProperty') + 4 + 26
    properties[texture_ref:texture_ref+4] = pack('<I',3)
    pos = data + len(b'NiTriShapeData')
    count, = unpack_from('<H',robe,pos)
    pos += 6
    vertices = list(iter_unpack('<3f',robe[pos:pos+12*count]))
    pos += 12*count + 4
    normals = list(iter_unpack('<3f',robe[pos:pos+12*count]))
    pos += 12*count + 26
    uv = list(iter_unpack('<2f',robe[pos:pos+8*count]))
    pos += 8*count
    triangles, indices = unpack_from('<HI',robe,pos)
    if indices != 3*triangles or pos+6+2*indices > end:
        raise ValueError('Unsupported pouch geometry')
    faces = []
    points = []
    remap = {}
    for tri in iter_unpack('<3H',robe[pos+6:pos+6+2*indices]):
        # Only the pouch lies entirely to the left of the robe's waist.
        if any(vertices[i][0] > -10 or vertices[i][1] > 6.8 for i in tri):
            continue
        for i in tri:
            if i not in remap:
                remap[i] = len(points)
                x,y,z = vertices[i]
                a,b,c = normals[i]
                # Bone04 axes: forward, down, left. Level the slanted pouch.
                outward = 5.65-(x+12)*1.15-.20*(y-2.3)
                points.append(((2-(z+8.8)*.93, -.65-(y-2.3)*.93, outward),
                               (-c,-b+.31*a,-a-.31*b), uv[i]))
        faces.append(tuple(remap[i] for i in tri))

    # A narrow leather sling follows the ribcage, crossing toward the
    # opposite shoulder. Sample the embossed belt strip in the same atlas.
    for j in range(49):
        angle = j*pi/24
        x = 3.2-1.2*cos(angle)
        y,z = -1.35-5.95*sin(angle), 5.25*cos(angle)
        i = len(points)
        for side in (-1,1):
            points.append(((x+side*.77,y,z),(0,-sin(angle),cos(angle)),
                           (.14+side*.11,.19+.78*(j%13)/12)))
        if j:
            faces.extend([(i-2,i,i-1),(i-1,i,i+1)])

    def string(value):
        return pack('<I',len(value)) + value

    def node(kind):
        return (string(kind)+string(b'Satchel') +
                pack('<iiH16f',-1,-1,12,0,0,0,1,0,0,0,1,0,0,0,1,1,0,0,0))

    result = robe[:44]+pack('<I',6)
    result += node(b'NiNode') + pack('<5I',0,0,1,1,0)
    result += node(b'NiTriShape') + pack('<5Ii',2,2,4,0,5,-1)
    result += properties + string(b'NiTriShapeData') + pack('<HI',len(points),1)
    result += b''.join(pack('<3f',*v) for v,_,_ in points) + pack('<I',1)
    result += b''.join(pack('<3f',*n) for _,n,_ in points)
    result += pack('<4fIHI',2,-1,0,10,0,1,1)
    result += b''.join(pack('<2f',*t) for _,_,t in points)
    result += pack('<HI',len(faces),3*len(faces))
    result += b''.join(pack('<3H',*f) for f in faces)
    return result + pack('<HII',0,1,0)
