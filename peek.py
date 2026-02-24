from archive import U8

arc = U8.load(open(r'C:\Users\quinn\Desktop\Wii Hacks\00_Wii Games\New Super Mario Bros Wii\reggie\WorldMap\RouteInfo.arc', 'rb').read())

for name, content in arc.files:
    if name == 'W1/pointW1.csv' and content:
        print("=== W1/pointW1.csv ===")
        print(content.decode('utf-8', errors='replace'))
        break
