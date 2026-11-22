"""Il processore: da testo, immagini e clip agli ingressi del modello.

Espande ogni segnaposto nella struttura che il modello si aspetta — che per
un'immagine include la **dimensione della griglia scritta come testo** — e
prepara i pixel e le forme d'onda.

Si registra su `AutoProcessor` con `install_auto_processor_patch`, che e' il
meccanismo con cui i pacchetti di mlx-vlm forniscono il proprio processore
quando transformers non conosce l'architettura.

Due cose che non sono dettagli:

* la normalizzazione audio a **-3 dBFS** appartiene a questo livello, non alla
  torre. L'estrattore di caratteristiche di WavTokenizer deliberatamente non
  trasforma il segnale, e chi salta questo passo ottiene codici validi e diversi
  da quelli del riferimento;
* il ridimensionamento delle immagini passa da **torchvision** quando c'e'. Il
  ripiego su Pillow costa lo 0,339 % dei codici, venticinque volte l'errore del
  percorso fedele.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
from transformers import AutoTokenizer
from transformers.processing_utils import ProcessorMixin

from ._audio_processing import SAMPLING_RATE, num_audio_codes, peak_normalize
from ._image_processing import code_grid_size, preprocess
from ._splice import expand_audio_placeholder, expand_image_placeholder
from ._trace import scrivi as _traccia

IMAGE_TOKEN, AUDIO_TOKEN = "<|image|>", "<|audio|>"
USER_START = "<|user_start|>"

# Le tre forme con cui un ospite puo' scrivere "qui c'e' un'immagine". LM Studio
# sceglie fra loro leggendo il modello di chat con delle espressioni regolari, e
# se non lo riconosce ripiega su `<image-1>`, `<image-2>`, ... (`main/index.js`,
# `imagesConfig`: `{type:'numbered', prefix:'<image-', suffix:'>'}`). Nessuna di
# queste e' il token di Apertus, e senza tradurle il modello riceve testo che
# parla di un'immagine invece dell'immagine.
FOREIGN_IMAGE = re.compile(r"<image-\d+>|<image>|<__image__>|\[img-\d+\]")
FOREIGN_AUDIO = re.compile(r"<audio-\d+>|<audio>|<__audio__>")


def insert_missing_placeholders(text: str, token: str, quanti: int) -> str:
    """Mette i segnaposto mancanti in testa all'ultimo turno utente.

    Chi ospita il modello non sempre passa i media al modello di chat. LM Studio
    rende il Jinja con il contenuto ridotto a testo, quindi il prompt arriva
    **senza** `<|image|>` anche quando l'utente ha allegato un'immagine: il
    modello riceve solo parole e risponde "non hai fornito alcuna immagine", che
    sembra un difetto della visione e non lo e'.

    Il segnaposto va **prima** del testo dell'utente, perche' e' li' che il
    modello ha visto i media in addestramento. Se non c'e' un turno utente —
    completamento grezzo — vanno in testa a tutto.
    """
    if quanti <= 0:
        return text
    aggiunta = token * quanti
    taglio = text.rfind(USER_START)
    if taglio < 0:
        return aggiunta + text
    taglio += len(USER_START)
    return text[:taglio] + aggiunta + text[taglio:]


class ImageProcessor:
    """Il ridimensionamento e la normalizzazione, isolati.

    mlx-vlm istanzia questa classe se l'architettura la espone, ed e' anche il
    punto in cui si sceglie il backend.
    """

    def __init__(self, config=None, backend: str = "auto"):
        self.backend = backend

    def preprocess(self, images):
        return [preprocess(image, backend=self.backend) for image in images]


class FeatureExtractor:
    """Dichiara la frequenza di campionamento, e serve a una cosa sola.

    `mlx_vlm.prepare_inputs` legge `processor.feature_extractor.sampling_rate`
    per decidere a che frequenza caricare una clip, e **senza questo oggetto
    ripiega su 16000**. La torre audio vuole 24000: a 16 kHz carica, gira, e da'
    codici sbagliati senza dire niente. Non e' l'estrattore di WavTokenizer —
    quello non trasforma il segnale — e' solo la frequenza, dichiarata dove
    l'ospite la cerca.
    """

    def __init__(self, sampling_rate: int = SAMPLING_RATE):
        self.sampling_rate = sampling_rate


class Apertus1p5Processor(ProcessorMixin):
    attributes = ["tokenizer"]
    tokenizer_class = "AutoTokenizer"

    def __init__(self, tokenizer, backend: str = "auto", **kwargs):
        super().__init__(tokenizer)
        self.image_processor = ImageProcessor(backend=backend)
        self.feature_extractor = FeatureExtractor(SAMPLING_RATE)
        self.sampling_rate = SAMPLING_RATE

    @classmethod
    def from_pretrained(cls, path, **kwargs):
        tokenizer = AutoTokenizer.from_pretrained(path)
        settings = {}
        config = Path(path) / "processor_config.json"
        if config.exists():
            settings = json.loads(config.read_text())
        return cls(tokenizer, backend=settings.get("backend", "auto"))

    # --- l'espansione --------------------------------------------------------

    def _expand(self, text: str, images, audio):
        """Sostituisce ogni segnaposto con la struttura completa, in ordine."""
        pixels, waveforms = [], []
        for image in images or []:
            array = preprocess(image, backend=self.image_processor.backend)
            pixels.append(array)
            rows, columns = code_grid_size(array.shape[1], array.shape[2])
            text = text.replace(IMAGE_TOKEN, expand_image_placeholder(rows, columns), 1)
        for clip in audio or []:
            clip = peak_normalize(np.asarray(clip, dtype=np.float32))
            waveforms.append(clip)
            text = text.replace(AUDIO_TOKEN, expand_audio_placeholder(num_audio_codes(clip.size)), 1)
        return text, pixels, waveforms

    def __call__(self, text=None, images=None, audio=None, return_tensors=None, **kwargs):
        import mlx.core as mx

        prompts = [text] if isinstance(text, str) else list(text or [""])
        if len(prompts) != 1:
            raise ValueError(
                "questo processore tratta un prompt per volta: i media si "
                "codificano singolarmente, e un lotto ne cambierebbe i codici"
            )
        images = list(images or [])
        audio = list(audio or [])
        _traccia(
            f"processore: immagini={len(images)} audio={len(audio)} "
            f"segnaposto={prompts[0].count(IMAGE_TOKEN)} coda={prompts[0][-300:]!r}"
        )
        prompts[0] = FOREIGN_IMAGE.sub(IMAGE_TOKEN, prompts[0])
        prompts[0] = FOREIGN_AUDIO.sub(AUDIO_TOKEN, prompts[0])
        for token, items, name in ((IMAGE_TOKEN, images, "immagine"), (AUDIO_TOKEN, audio, "audio")):
            presenti = prompts[0].count(token)
            if presenti == 0 and items:
                # Nessun segnaposto e dei media: chi ospita non li ha passati al
                # modello di chat. Si mettono noi, invece di rifiutare — vedi
                # `insert_missing_placeholders`.
                prompts[0] = insert_missing_placeholders(prompts[0], token, len(items))
                presenti = len(items)
            if presenti != len(items):
                # Qui i segnaposto ci sono ma non tornano: e' un disallineamento
                # vero, e indovinare quale media va dove darebbe un'uscita
                # plausibile e sbagliata.
                raise ValueError(
                    f"{presenti} segnaposto di {name} contro {len(items)} media"
                )

        expanded, pixels, waveforms = self._expand(prompts[0], images, audio)
        ids = np.array(self.tokenizer.encode(expanded, add_special_tokens=False), dtype=np.int64)

        out = {
            "input_ids": mx.array(ids)[None],
            "attention_mask": mx.ones((1, len(ids)), dtype=mx.int32),
        }
        if pixels:
            out["pixel_values"] = [mx.array(p) for p in pixels]
        if waveforms:
            out["input_features"] = [mx.array(w.reshape(1, -1, 1)) for w in waveforms]
        # Local patch: materialise here. mlx_vlm.server builds these arrays on the
        # request thread and uses them on its GPU thread; a lazy array is bound to
        # the creating thread's stream and fails there with "There is no Stream(gpu, N)".
        mx.eval([a for v in out.values() for a in (v if isinstance(v, list) else [v])])
        return out

    def apply_chat_template(self, conversation, **kwargs):
        return self.tokenizer.apply_chat_template(conversation, **kwargs)

    def batch_decode(self, *args, **kwargs):
        return self.tokenizer.batch_decode(*args, **kwargs)

    def decode(self, *args, **kwargs):
        return self.tokenizer.decode(*args, **kwargs)


def _register_with_auto_processor() -> None:
    """Fa in modo che `AutoProcessor.from_pretrained` restituisca questo processore.

    Senza questo passo mlx-vlm non trova un processore per `apertus1p5` e
    ripiega sul **tokenizer**: il modello si carica, risponde, e le immagini
    spariscono in silenzio — nessun errore, solo un'uscita che parla d'altro.

    mlx-vlm recente offre `install_auto_processor_patch`. Le versioni su PyPI
    non ce l'hanno, e li' un `try/except ImportError` che si limita a passare
    oltre lascia il modello mezzo rotto. Quindi c'e' un ripiego che fa la stessa
    cosa da se': avvolge `AutoProcessor.from_pretrained` e intercetta le
    cartelle il cui `config.json` dichiara `model_type: apertus1p5`.
    """
    try:
        from mlx_vlm.models.base import install_auto_processor_patch
    except ImportError:
        pass
    else:
        install_auto_processor_patch("apertus1p5", Apertus1p5Processor)
        return

    from transformers import AutoProcessor

    if getattr(AutoProcessor.from_pretrained, "_apertus1p5", False):
        return
    precedente = AutoProcessor.from_pretrained

    @classmethod
    def intercetta(cls, percorso, **kwargs):
        try:
            config = Path(percorso) / "config.json"
            if config.is_file() and json.loads(config.read_text()).get("model_type") == "apertus1p5":
                return Apertus1p5Processor.from_pretrained(percorso)
        except (OSError, ValueError):
            pass
        return precedente(percorso, **kwargs)

    intercetta.__func__._apertus1p5 = True
    AutoProcessor.from_pretrained = intercetta


_register_with_auto_processor()

__all__ = ["Apertus1p5Processor", "ImageProcessor"]
