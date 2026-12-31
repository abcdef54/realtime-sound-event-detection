// Runs the INT8 feature network of a detector on a stream of spectrum frames, in about 60 KB of memory.
//
// The input is one network file, made by rsed_c/host/gen_net.py in the layout for the chip. The results equal those of TensorFlow Lite Micro.
//
//   first part   the layers up to the first squeeze block run row by row while the audio arrives. A row is one moment in
//                time. Only the last few rows of each layer are kept. A window starts every second and lasts two seconds,
//                so its first half is already done when it starts. Only the few rows at both ends of a window differ,
//                because the audio is reflected there. Short extra passes compute those rows.
//   second part  the smaller layers run at the end of a window, on whole tensors that share one arena.
//
// Input frames are bytes: the INT8 value plus 128. Plain C99, no allocation, no platform code.
#pragma once
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define RSED_NET_ROWS 16       // layers of the first part, at most
#define RSED_NET_OUTPUTS 12

typedef struct rsed_net_op rsed_net_op_t;

typedef struct {
    int32_t magic, version, bytes, constants;     // bytes: length of the file
    int32_t roll_ops, chain_ops_end, rest_ops, outputs;
    int32_t arena_bytes, rows_bytes, pass_bytes;  // rows_bytes: all kept rows, pass_bytes: those of an extra pass
    int32_t window, window_end, hop_rows;         // place of the tensor between the two parts, rows of one hop
    int32_t zero, scratch_bytes, free, extra, reserved;
    uint32_t crc;             // CRC-32 of the bytes after this header
    float scale, unused;      // the input: value = (byte - zero) x scale
    uint8_t model_sha256[32]; // of the .tflite file that this file comes from
} rsed_net_file_t;

typedef struct {
    const rsed_net_op_t* ops;
    int count;
    uint8_t *rings, *out;
    uint8_t pos[RSED_NET_ROWS], due[RSED_NET_ROWS];
    int made, out_rows, interleaved;
} rsed_net_pass_t;

typedef struct {
    const rsed_net_file_t* file;
    const rsed_net_op_t* ops;
    const uint8_t* constants;
    const int32_t* out_at;
    uint8_t *arena, *half;
    uint8_t *pixels, *row, *columns, *weights;  // scratch of one row
    rsed_net_pass_t main, edge;
    int rows;       // rows of the first part since the start of the current window
    int edge_open;  // the pass over the start of a window is running
    int finished;   // the arena holds the outputs of a window
} rsed_net_t;

// Bytes that `rsed_net_open` needs as `rows`: they keep their content between calls. Both blocks are aligned to 16 bytes.
int rsed_net_rows_bytes(const void* file);
int rsed_net_arena_bytes(const void* file);

// Returns 0 when the file does not fit this version.
int rsed_net_open(rsed_net_t* net, const void* file, uint8_t* rows, uint8_t* arena);
void rsed_net_reset(rsed_net_t* net);

// Frame t of the current stream, as 128 bytes. A window that starts at frame s needs these calls, in this order:
//   rsed_net_start, then rsed_net_edge with its frames 0 and 1 (they contain reflected audio)
//   rsed_net_frame with frames s, s + 1, ... of the stream. The other windows use the same frames.
//   rsed_net_finish with its frame 199, after frame s + 198 and before frame s + 199.
// The start of a window comes after frame s + 1 and before frame s + 2.
void rsed_net_frame(rsed_net_t* net, const uint8_t* frame);
void rsed_net_start(rsed_net_t* net);
void rsed_net_edge(rsed_net_t* net, const uint8_t* frame);
void rsed_net_finish(rsed_net_t* net, const uint8_t* last);

// INT8 values of output k after rsed_net_finish. They stay until the next call.
const int8_t* rsed_net_output(const rsed_net_t* net, int k, int* length);

#ifdef __cplusplus
}
#endif
