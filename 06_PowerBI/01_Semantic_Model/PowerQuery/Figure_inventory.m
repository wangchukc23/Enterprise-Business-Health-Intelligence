let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_figure_inventory.csv"), [Delimiter=",", Columns=9, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Stage", type text}, {"Figure", type text}, {"Width", Int64.Type}, {"Height", Int64.Type}, {"SHA256_PNG", type text}, {"SHA256_SVG", type text}, {"PNGPath", type text}, {"SVGPath", type text}, {"Usage", type text}}, "en-US")
in
    Typed
