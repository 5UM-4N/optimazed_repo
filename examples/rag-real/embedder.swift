import Foundation
import NaturalLanguage

// Reads {"texts": ["..."], "language": "auto"} from stdin and writes
// {"model": "...", "dimension": N, "vectors": [[...]]} to stdout.
// Uses Apple's on-device contextual embeddings; no network access.

struct Request: Decodable {
    let texts: [String]
    let language: String?
}

struct Response: Encodable {
    let model: String
    let dimension: Int
    let vectors: [[Double]]
    let languages: [String]
}

func fail(_ message: String) -> Never {
    let payload = ["error": message]
    if let data = try? JSONSerialization.data(withJSONObject: payload) {
        FileHandle.standardOutput.write(data)
        FileHandle.standardOutput.write("\n".data(using: .utf8)!)
    }
    exit(2)
}

let input = FileHandle.standardInput.readDataToEndOfFile()
let request: Request
do {
    request = try JSONDecoder().decode(Request.self, from: input)
} catch {
    fail("invalid input: \(error.localizedDescription)")
}

if request.texts.isEmpty {
    fail("texts must not be empty")
}

// NLLanguageRecognizer misclassifies short mixed-language text such as
// Russian prose with English API terms. The contextual models are
// script-based, so count Cyrillic and Latin letters instead.
func detectLanguage(_ text: String) -> NLLanguage {
    if let requested = request.language, requested != "auto" {
        return NLLanguage(rawValue: requested)
    }
    var cyrillic = 0
    var latin = 0
    for scalar in text.unicodeScalars {
        switch scalar.value {
        case 0x0400...0x04FF:
            cyrillic += 1
        case 0x0041...0x005A, 0x0061...0x007A:
            latin += 1
        default:
            break
        }
    }
    if cyrillic > 0 && cyrillic >= latin {
        return .russian
    }
    if let dominant = NLLanguageRecognizer.dominantLanguage(for: text) {
        return dominant
    }
    return .english
}

func embedding(for language: NLLanguage) -> NLContextualEmbedding? {
    guard let embedding = NLContextualEmbedding(language: language) else {
        return NLContextualEmbedding(language: .english)
    }
    return embedding
}

var cache: [NLLanguage: NLContextualEmbedding] = [:]
var loaded: Set<NLLanguage> = []
var vectors: [[Double]] = []
var dimension = 0
var languages: [String] = []

for text in request.texts {
    let language = detectLanguage(text)
    guard let embedding = cache[language] ?? embedding(for: language) else {
        fail("contextual embedding is unavailable for \(language.rawValue)")
    }
    cache[language] = embedding
    if !loaded.contains(language) {
        do {
            try embedding.load()
        } catch {
            fail("cannot load model for \(language.rawValue): \(error.localizedDescription)")
        }
        loaded.insert(language)
    }
    dimension = embedding.dimension
    if !languages.contains(language.rawValue) {
        languages.append(language.rawValue)
    }

    do {
        let result = try embedding.embeddingResult(for: text, language: language)
        var sum = [Double](repeating: 0, count: embedding.dimension)
        var count = 0
        result.enumerateTokenVectors(in: text.startIndex..<text.endIndex) { vector, _ in
            for index in 0..<min(sum.count, vector.count) {
                sum[index] += Double(vector[index])
            }
            count += 1
            return true
        }
        if count == 0 {
            fail("no tokens for input of length \(text.count)")
        }
        for index in 0..<sum.count {
            sum[index] /= Double(count)
        }
        let norm = sqrt(sum.reduce(0.0) { $0 + $1 * $1 })
        if norm > 0 {
            for index in 0..<sum.count {
                sum[index] /= norm
            }
        }
        vectors.append(sum)
    } catch {
        fail("cannot embed text: \(error.localizedDescription)")
    }
}

let response = Response(
    model: "apple-nlcontextual",
    dimension: dimension,
    vectors: vectors,
    languages: languages
)
do {
    let data = try JSONEncoder().encode(response)
    FileHandle.standardOutput.write(data)
    FileHandle.standardOutput.write("\n".data(using: .utf8)!)
} catch {
    fail("cannot encode response: \(error.localizedDescription)")
}
