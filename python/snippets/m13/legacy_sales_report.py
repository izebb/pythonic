import os, csv, sys

f = open(os.path.join("data", "sales_raw.csv"))
r = csv.reader(f)
header = next(r)
data = []
for row in r:
    data.append(row)
f.close()

# remove duplicate rows
uniq = []
for i in range(len(data)):
    if data[i] in uniq:
        continue
    uniq.append(data[i])

ri = header.index("region")
pi = header.index("unit_price")
qi = header.index("quantity")
vi = header.index("revenue")

rev = {}
cnt = {}
prices = []
bad = []
for row in uniq:
    reg = row[ri].strip().title()
    if reg == "" or reg == "N/A" or reg == "-":
        reg = "Unknown"
    if reg in rev:
        rev[reg] = rev[reg] + float(row[vi])
        cnt[reg] = cnt[reg] + 1
    else:
        rev[reg] = float(row[vi])
        cnt[reg] = 1
    p = row[pi]
    try:
        p = float(p.replace("$", "").replace(",", ""))
        prices.append(p)
    except:
        pass
    q = int(row[qi])
    if q <= 0 or q > 50:
        bad.append(row[0])

print("Rows read: %d" % len(data))
print("Duplicates removed: %d" % (len(data) - len(uniq)))
print("Prices parsed: " + str(len(prices)) + " of " + str(len(uniq)))
print("Mean unit price: %.2f" % (sum(prices) / len(prices)))
print("Bad quantities: " + str(len(bad)) + " (" + ", ".join(bad[:3]) + ", ...)")
print("Revenue by region:")
for k in sorted(rev, key=lambda k: rev[k], reverse=True):
    print("  %-8s %10.2f  (%d lines)" % (k, rev[k], cnt[k]))
