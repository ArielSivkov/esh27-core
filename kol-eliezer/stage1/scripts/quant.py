import llama_cpp, ctypes
p=llama_cpp.llama_model_quantize_default_params(); p.ftype=llama_cpp.LLAMA_FTYPE_MOSTLY_Q4_K_M; p.nthread=4
r=llama_cpp.llama_model_quantize(b"llm/instruct-f16.gguf", b"llm/instruct-ours-q4.gguf", ctypes.byref(p)); print("quantize rc",r)
