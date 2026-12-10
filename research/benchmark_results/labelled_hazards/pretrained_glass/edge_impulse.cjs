// Stream PCM frames through the vendor's public Node.js WASM deployment.
const { resolve } = require("node:path");
const runtime = require(resolve(process.argv[2]));

runtime.onRuntimeInitialized = async () => {
    const status = runtime.init();
    if (typeof status === "number" && status !== 0) throw new Error(`Edge Impulse init failed (${status})`);
    const props = runtime.get_properties();
    const size = props.input_features_count;
    const bytes = size * Float32Array.BYTES_PER_ELEMENT;
    const address = runtime._malloc(bytes);
    process.stdout.write(JSON.stringify({frequency: props.frequency, inputSize: size}) + "\n");
    props.delete();

    let remaining = Buffer.alloc(0);
    for await (const chunk of process.stdin) {
        const data = Buffer.concat([remaining, chunk]);
        const count = Math.floor(data.length / bytes);
        const response = Buffer.alloc(4 * count);
        for (let i = 0; i < count; i++) {
            runtime.HEAPU8.set(data.subarray(i * bytes, (i + 1) * bytes), address);
            const result = runtime.run_classifier(address, size, false);
            if (result.result !== 0) throw new Error(`Edge Impulse inference failed (${result.result})`);
            let score;
            for (let j = 0; j < result.size(); j++) {
                const label = result.get(j);
                if (/glass/i.test(label.label)) score = label.value;
                label.delete();
            }
            result.delete();
            if (score === undefined) throw new Error("No glass-breaking output");
            response.writeFloatLE(score, i * 4);
        }
        if (count) process.stdout.write(response);
        remaining = data.subarray(count * bytes);
    }
    runtime._free(address);
    if (remaining.length) throw new Error("Partial PCM frame");
};
