This folder holds no data. The survey answers of the 212 valve-making plants are the authors' own and were never published.
To run the chain, put their plant file here as survey.csv (one row per plant), and columns.tsv (ours, theirs) built from
code/columns-template.tsv when their column names differ from ours. The names, units and codes the code expects are in
code/columns-template.tsv and log/frozen.txt. python3 test/make_fake.py <folder> 212 11 writes a made-up example of the layout.
Then: python3 code/run_all.py inputs out, and python3 -I test/compare.py out --targets test/targets.tsv.
