// One length-prefixed UTF-8 packet per request. Vocabulary only. No generation.
#include <llama.h>
#include <iostream>
#include <string>
#include <vector>

int main(int argc, char **argv) {
    if (argc != 2) return 1;
    auto params = llama_model_default_params();
    params.vocab_only = true;
    params.n_gpu_layers = 0;
    auto model = llama_model_load_from_file(argv[1], params);
    if (!model) return 2;
    const auto vocab = llama_model_get_vocab(model);
    std::string text;
    std::vector<llama_token> tokens;
    int size;
    while (std::cin >> size) {
        if (size < 1 || size > 128000 || std::cin.get() != '\n') return 3;
        text.resize(size);
        if (!std::cin.read(text.data(), size)) return 4;
        tokens.resize(size+32);
        int n = llama_tokenize(vocab, text.data(), size, tokens.data(), size+32, false, false);
        if (n <= 0) return 5;
        std::cout << n << std::endl;
    }
    llama_model_free(model);
    return std::cin.eof() ? 0 : 6;
}
