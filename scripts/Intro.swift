import AppKit
import Foundation
// Emits 72 RGBA frames to stdout. The interface is a clearly labelled demonstration.
let arguments = CommandLine.arguments
guard arguments.count == 4 else {
    FileHandle.standardError.write(Data("intro title initialLabel selectedLabel\n".utf8))
    exit(2)
}
let title = arguments[1]
let original = arguments[2]
let selected = arguments[3]
typealias F = CGFloat
func clamp(_ v:F)->F { min(1,max(0,v)) }
func inter(_ v:F,_ a:F,_ b:F) -> F { a+(b-a)*v }
func mix(_ a:Int,_ b:Int,_ u:F=0, _ alpha:F=1)->NSColor {
  func channel(_ bit:Int)->F { inter(clamp(u),F((a>>bit)&255),F((b>>bit)&255))/255 }
  return NSColor(srgbRed:channel(16),green:channel(8),blue:channel(0),alpha:alpha)
}
func c(_ a:Int,_ alpha:F=1)->NSColor {mix(a,a,0,alpha)}
func box(_ x:F,_ y:F,_ w:F,_ h:F,_ r:F,_ co:NSColor,_ shadow:F=0,_ sy:F=0,_ opacity:F=0.13) {
 NSGraphicsContext.saveGraphicsState()
 if shadow>0 {let s=NSShadow();s.shadowBlurRadius=shadow*4;s.shadowColor=c(0x0a1120,opacity);s.shadowOffset=NSSize(width:0,height:-sy*4);s.set()}
 let p=NSBezierPath(roundedRect:NSRect(x:x,y:y,width:w,height:h),xRadius:r,yRadius:r); co.setFill();p.fill()
 NSGraphicsContext.restoreGraphicsState()
}
func disk(_ x:F,_ y:F,_ r:F,_ co:NSColor){
 co.setFill();NSBezierPath(ovalIn:NSRect(x:x-r,y:y-r,width:2*r,height:2*r)).fill()
}
func line(_ arr:[(F,F)],_ width:F=1.4,_ co:NSColor = c(0x0b0b0b)) {
 let p=NSBezierPath()
 for (i,pt) in arr.enumerated(){if i==0{p.move(to:NSPoint(x:pt.0,y:pt.1))}else{p.line(to:NSPoint(x:pt.0,y:pt.1))}}
 p.lineWidth=width;p.lineCapStyle = .round;p.lineJoinStyle = .round;co.setStroke();p.stroke()
}
func txt(_ s:String,_ x:F,_ cy:F,_ size:F,_ style:NSFont.Weight,_ color:NSColor,_ center:Bool=false,_ maxWidth:F=0,_ face:String="") {
 var font = NSFont(name:face,size:size) ?? NSFont.systemFont(ofSize:size,weight:style)
 var attributes:[NSAttributedString.Key:Any]=[.font:font,.foregroundColor:color]
 let t=s as NSString;let width=t.size(withAttributes:attributes).width
 if maxWidth>0 && width>maxWidth {font=NSFont(name:face,size:font.pointSize*maxWidth/width) ?? NSFont.systemFont(ofSize:size*maxWidth/width,weight:style); attributes[.font]=font}
 let dim=t.size(withAttributes:attributes)
 t.draw(at:NSPoint(x:center ? x-dim.width/2 : x, y:cy-dim.height/2),withAttributes:attributes)
}
func cursor(_ x:F,_ y:F,_ z:F){
 let p=NSBezierPath()
 let pts:[(F,F)]=[(0,0),(3.4,19.6),(7.3,14.7),(12,22.7),(15.5,20.7),(10.6,13.2),(17.9,12.7)]
 for (i,v) in pts.enumerated(){let pt=NSPoint(x:x+v.0*z,y:y+v.1*z);if i==0{p.move(to:pt)}else{p.line(to:pt)}}
 p.close();p.lineWidth=1.25;p.lineJoinStyle = .round
 NSGraphicsContext.saveGraphicsState()
 let s=NSShadow();s.shadowColor=c(0x000000,0.45);s.shadowOffset=NSSize(width:2,height:-5);s.shadowBlurRadius=9;s.set()
 c(0x090909).setFill();p.fill();c(0xffffff).setStroke();p.stroke();NSGraphicsContext.restoreGraphicsState()
}
func make(_ f:Int){
 let t=F(f)*30/29
 func ease(_ a:F,_ b:F)->F { let u=clamp((t-a)/(b-a));return u*u*(3-2*u) }
 func pulse(_ a:F)->F { max(0,1-abs(t-a)/2.4) }
 let buf=NSBitmapImageRep(bitmapDataPlanes:nil,pixelsWide:1920,pixelsHigh:1080,bitsPerSample:8,samplesPerPixel:4,hasAlpha:true,isPlanar:false,colorSpaceName:.deviceRGB,bytesPerRow:1920*4,bitsPerPixel:32)!
 let ctx=NSGraphicsContext(bitmapImageRep:buf)!.cgContext
 ctx.translateBy(x:0,y:1080);ctx.scaleBy(x:4,y:-4)
 NSGraphicsContext.saveGraphicsState()
 NSGraphicsContext.current=NSGraphicsContext(cgContext:ctx,flipped:true)
 let black=c(0x101010)
 box(0,0,480,270,0,c(0xf6f6f5))
 box(24.2,69.1,431.6,108.9,18.8,c(0xfefefe),15,4.2,0.115)
 txt(title,240,101.5,23,.bold,c(0x090909),true,390,"PingFangSC-Semibold")
 line([(50.5,148),(64.1,148)],1.5);line([(57.3,141.2),(57.3,154.8)],1.5)
 let active=t>=27.3
 let shown=ease(7.4,12.6)*(1-ease(36,42.7))
 box(78,131.7,152,32.6,16.3,mix(0xf2f2f0,0xeaeae8,shown))
 txt(active ? selected : original,90,147.5,14.8,.medium,black,false,107)
 let angle=2.6*(1-2*shown)
 line([(203.7,148-angle),(208.5,148+angle),(213.3,148-angle)],1.38)
 txt("操作演示",422.5,250.5,7.9,.regular,c(0x999998),false,0,"PingFangSC-Regular")
 if shown>0 {
  ctx.saveGState();ctx.setAlpha(shown);ctx.beginTransparencyLayer(auxiliaryInfo:nil)
  ctx.translateBy(x:170,y:169-5*(1-shown));ctx.scaleBy(x:0.95+0.05*shown,y:0.90+0.10*shown);ctx.translateBy(x:-170,y:-169)
  box(78,170,181.3,76.7,12.4,c(0xfefefe),9,3.5,0.175)
  if t>19 {box(82.1,174,172.8,33.2,10,c(0xefefee))}
  txt(selected,94.1,190.3,16.2,.medium,black,false,124)
  txt(original,94.1,225.7,16.2,.medium,black,false,124)
  let cy:F=active ? 190.5:225.6
  line([(226.7,cy+0.1),(231.2,cy+4.6),(241,cy-5)],1.7)
  ctx.endTransparencyLayer();ctx.restoreGState()
 }
 if t < 62 {
  let r:F=17.65-2.15*pulse(60)
  disk(419.8,148,r,mix(0x101010,0x785936,ease(57.4,60)))
  line([(419.8,155.8),(419.8,140.1)],1.7,c(0xffffff));line([(412.6,147.6),(419.8,140.1),(427,147.6)],1.7,c(0xffffff))
  let x:F=257-50*ease(0,8.8)+8*ease(11,20)-7*ease(20,30)+212*ease(32.4,55.6)
  let y:F=176-26*ease(0,8.8)+36*ease(11,20)+6*ease(20,30)+2*ease(32,43)-42*ease(43.5,56)
  cursor(x,y,1-0.14*(pulse(8.5)+pulse(27.5)+pulse(60)))
 } else {
  let a=clamp((t-62)/5)
  let q=1-pow(1-a,2)
  let radius:F=16+7*(t-62)+4.4*pow(max(0,t-62.7),2)
  disk(inter(q,419.8,240),inter(q,148,135),radius,c(0xebc477))
  box(0,0,480,270,0,c(0xfff6e4,ease(63.3,73.65)))
 }
 NSGraphicsContext.restoreGraphicsState()
 FileHandle.standardOutput.write(Data(bytes:buf.bitmapData!,count:1920*1080*4))
}
for i in 0..<72 {autoreleasepool{make(i)}}
