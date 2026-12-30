// One normalized, upright PNG on stdin. The helper never receives a filename.
import Foundation
import Vision

let request = VNRecognizeAnimalsRequest()
request.revision = VNRecognizeAnimalsRequestRevision2
let handler = VNImageRequestHandler(data: FileHandle.standardInput.readDataToEndOfFile(),
                                    orientation: .up, options: [:])
do {
    try handler.perform([request])
} catch {
    exit(1)
}
guard let observations = request.results else { exit(1) }

struct Detection: Encodable {
    let box: [Double]
    let score: Float
    var face: [[Double]]?
    var multiplePoses: Bool?
}

var dogs = [Detection]()
for observation in observations {
    let labels = observation.labels.sorted { $0.confidence > $1.confidence }
    guard let first = labels.first, first.identifier == VNAnimalIdentifier.dog.rawValue,
          labels.count == 1 || first.confidence > labels[1].confidence else { continue }
    // Vision uses a lower-left origin. The region editor uses a top-left origin.
    let b = observation.boundingBox
    let box = [b.minX, 1 - b.maxY, b.maxX, 1 - b.minY].map { min(1, max(0, Double($0))) }
    dogs.append(Detection(box: box, score: first.confidence))
}
// A dog box alone can include a distant or obscured head. Require one pose
// before associating any landmarks with a dog. Never choose among animals.
if dogs.count == 1 {
    guard #available(macOS 14.0, *) else { exit(1) }
    let pose = VNDetectAnimalBodyPoseRequest()
    pose.revision = VNDetectAnimalBodyPoseRequestRevision1
    do {
        try handler.perform([pose])
    } catch {
        exit(1)
    }
    guard let animals = pose.results else { exit(1) }
    if animals.count == 1 {
        let joints: [VNAnimalBodyPoseObservation.JointName] = [
            .nose, .leftEye, .rightEye, .leftEarTop, .rightEarTop
        ]
        dogs[0].face = joints.map { joint in
            guard let point = try? animals[0].recognizedPoint(joint),
                  point.confidence > 0 else { return [] }
            return [point.location.x, 1 - point.location.y, Double(point.confidence)]
        }
    } else {
        dogs[0].face = []
        // Never retry a group as though the original photo had no pose.
        if animals.count > 1 { dogs[0].multiplePoses = true }
    }
}
FileHandle.standardOutput.write(try JSONEncoder().encode(dogs))
