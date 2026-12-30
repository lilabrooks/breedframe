# Third-party notices

BreedFrame's original code and documentation use the [MIT license](LICENSE). Third-party photographs and models retain their separately attributed licenses.

- [Model and demo-photo notices](README.md#accuracy-models-and-data) identify model revisions, authors and licenses.
- [PekingU RT-DETRv2 R50](https://huggingface.co/PekingU/rtdetr_v2_r50vd/tree/282494075698cab9faa1096ae26856890030c817) is downloaded at setup under [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0). The [authors describe the detector](https://arxiv.org/abs/2407.17140).
- The [Open Images test set](https://storage.googleapis.com/openimages/web/download_v7.html) contributed public evaluation photographs. The [input manifest](docs/evidence/scout-pairs/inputs.csv) records the source, photographer credit and image license. Google provides [Open Images annotations](https://storage.googleapis.com/openimages/web/factsfigures.html) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Source photographs stay outside the repository.
- [Google SigLIP 2 Base](https://huggingface.co/google/siglip2-base-patch16-224/tree/75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2) is downloaded separately at setup. Google lists the checkpoint under [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0).
- O. M. Parkhi, A. Vedaldi, A. Zisserman and C. V. Jawahar created the [Oxford-IIIT Pet dataset](https://www.robots.ox.ac.uk/~vgg/data/pets/). Original image owners retain copyright. The [training manifest](docs/evidence/photo-screen/split.csv) and [linear coefficients](breedframe/lookalikes.npy) are supplied under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The [fitting script](scripts/fit_photo_screen.py) filters duplicates, computes image features and fits a linear model. The repository includes no training photos.
- [Screenshot credits and changes](docs/screenshots/README.md) distinguish the current [Oxford-IIIT Pet](https://www.robots.ox.ac.uk/~vgg/data/pets/) examples under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) from historical captures of the demo Beagle under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).
- [V2 photo attribution](docs/evidence/photo-set-v2/attribution.md), [paired-control attribution](docs/evidence/paired-suitability/attribution.md), and [new-identity attribution](docs/evidence/identity-comparison/attribution.md) record the evaluation sources.
- Full external page captures were excluded from publication; see the [source archive](docs/evidence/frozen-sources/README.md).

The application license does not replace these third-party terms.
