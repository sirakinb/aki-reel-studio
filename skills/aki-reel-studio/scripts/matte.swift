import Foundation
import Vision
import AVFoundation
import CoreVideo
import CoreImage

let asset = AVURLAsset(url: URL(fileURLWithPath:CommandLine.arguments[1]))
let reader = try AVAssetReader(asset:asset)
let output = AVAssetReaderTrackOutput(track:asset.tracks(withMediaType:.video).first!,outputSettings:[kCVPixelBufferPixelFormatTypeKey as String:kCVPixelFormatType_32BGRA])
output.alwaysCopiesSampleData=false
reader.add(output)
let matte=VNGeneratePersonSegmentationRequest()
matte.qualityLevel = .accurate
matte.outputPixelFormat = kCVPixelFormatType_OneComponent8
let seq=VNSequenceRequestHandler()
var n=0
let idx=Set(try String(contentsOfFile:"work/index.txt",encoding:.utf8).split(separator:" ").compactMap{Int($0)})
reader.startReading()
while let sb=output.copyNextSampleBuffer() {
    if idx.contains(n) {
        do {
            try autoreleasepool {
                guard let pb=CMSampleBufferGetImageBuffer(sb) else {return}
                try seq.perform([matte], on:pb)
                guard let m=matte.results?.first?.pixelBuffer else {throw NSError(domain:"No mask",code:1)}
                CVPixelBufferLockBaseAddress(m,.readOnly)
                defer { CVPixelBufferUnlockBaseAddress(m,.readOnly) }
                let w=CVPixelBufferGetWidth(m),h=CVPixelBufferGetHeight(m),stride=CVPixelBufferGetBytesPerRow(m)
                let data=Data(bytesNoCopy: CVPixelBufferGetBaseAddress(m)!,count:h*stride,deallocator:.none)
                let cg=CGImage(width:w,height:h,bitsPerComponent:8,bitsPerPixel:8,bytesPerRow:stride,space:CGColorSpaceCreateDeviceGray(),bitmapInfo:CGBitmapInfo(rawValue:0),provider:CGDataProvider(data:data as CFData)!,decode:nil,shouldInterpolate:true,intent:.defaultIntent)!
                let ct=CGContext(data:nil,width:540,height:960,bitsPerComponent:8,bytesPerRow:540,space:CGColorSpaceCreateDeviceGray(),bitmapInfo:0)!
                ct.interpolationQuality = .high
                ct.draw(cg,in:CGRect(x:0,y:0,width:540,height:960))
                let f=CGImageDestinationCreateWithURL(URL(fileURLWithPath:"work/masks/\(n).png") as CFURL,"public.png" as CFString,1,nil)!
                CGImageDestinationAddImage(f,ct.makeImage()!,nil)
                CGImageDestinationFinalize(f)
            }
        } catch { print("frame error",n,error);exit(1) }
    }
    if n>=idx.max()! {break}
    n+=1
}
print("completed",n,reader.error as Any)
