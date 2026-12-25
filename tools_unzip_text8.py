# extract the single member of text8.zip next to it (no code from the archive is run)
import sys, zipfile, os
z = sys.argv[1]
with zipfile.ZipFile(z) as f:
    names = f.namelist()
    print("members:", names, [f.getinfo(n).file_size for n in names])
    assert names == ["text8"], names
    f.extract("text8", os.path.dirname(z))
print("ok")
