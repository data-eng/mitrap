(for f in * ; do ~debian/live/parsers/soundscape.sh "$f" aa 'Athens - Patission - HR' ; done) | tee >(grep '^sound' > ../soundscape.lp) | grep -v '^sound' > ../soundscape.csv


