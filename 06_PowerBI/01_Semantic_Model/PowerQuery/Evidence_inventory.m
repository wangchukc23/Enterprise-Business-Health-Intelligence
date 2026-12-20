let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_evidence_inventory.csv"), [Delimiter=",", Columns=7, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Stage", type text}, {"RelativePath", type text}, {"Name", type text}, {"SHA256", type text}, {"Bytes", Int64.Type}, {"Type", type text}, {"Restricted", type logical}}, "en-US")
in
    Typed
