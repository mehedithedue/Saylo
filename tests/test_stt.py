import numpy as np
import soundfile as sf

from voice_agent.stt import read_wav


def test_read_wav_downmixes_and_resamples(tmp_path):
    wav = tmp_path / "stereo.wav"
    samples = np.tile([0.75, -0.25], (4410, 1))
    sf.write(wav, samples, 44_100, subtype="PCM_16")

    pcm = read_wav(wav)

    assert pcm.shape == (1600,)
    assert pcm.dtype == np.float32
    assert pcm.flags.c_contiguous
    np.testing.assert_allclose(pcm[100:-100], 0.25, atol=0.001)
