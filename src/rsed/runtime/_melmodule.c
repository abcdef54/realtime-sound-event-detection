#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include "rsed_mel.h"

// Keep NumPy out of the build dependencies. The Python wrapper supplies
// contiguous, native-endian int16 PCM. Return mel-major float32 bytes.
static PyObject *compute(PyObject *self, PyObject *arg)
{
    Py_buffer pcm;
    if (PyObject_GetBuffer(arg, &pcm, PyBUF_SIMPLE) < 0)
        return NULL;
    Py_ssize_t n = pcm.len / sizeof(int16_t);
    if (n < 514 || n > INT_MAX / 2 || pcm.len % 2 || (uintptr_t)pcm.buf % 2) {
        PyBuffer_Release(&pcm);
        return PyErr_Format(PyExc_ValueError, "expected aligned int16 PCM with at least 514 samples");
    }
    Py_ssize_t frames = rsed_mel_frames((int)n);
    PyObject *out = PyBytes_FromStringAndSize(NULL, 128 * frames * sizeof(float));
    if (out) {
        float *data = (float *)PyBytes_AS_STRING(out);
        Py_BEGIN_ALLOW_THREADS
        rsed_mel_compute(pcm.buf, (int)n, data);
        Py_END_ALLOW_THREADS
    }
    PyBuffer_Release(&pcm);
    return out;
}

static PyMethodDef methods[] = {
    {"compute", compute, METH_O, "Compute log-mel frames for mono 32 kHz PCM."},
    {NULL, NULL, 0, NULL}
};
static struct PyModuleDef module = {PyModuleDef_HEAD_INIT, "_mel", NULL, -1, methods};

PyMODINIT_FUNC PyInit__mel(void)
{
    rsed_mel_init();
    return PyModule_Create(&module);
}
