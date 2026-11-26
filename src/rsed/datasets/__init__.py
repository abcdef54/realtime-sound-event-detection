from . import aob, cochlscene, dcase2020t2, esc50, sins, tut_asc2016, tut_rare2017
from .aob import AOBDataset
from .base import DATASETS, AnomalyDataset, AudioDataset, TaggingDataset
from .dcase2020t2 import DCASE2020T2Dataset
from .esc50 import ESC50Dataset
from .tut_asc2016 import TUTASC2016Dataset
from .tut_rare2017 import TUTRare2017Dataset

__all__ = ["DATASETS", "AOBDataset", "AnomalyDataset", "AudioDataset", "DCASE2020T2Dataset", "ESC50Dataset",
           "TUTASC2016Dataset", "TUTRare2017Dataset", "TaggingDataset", "aob", "cochlscene", "dcase2020t2", "esc50", "sins", "tut_asc2016",
           "tut_rare2017"]
