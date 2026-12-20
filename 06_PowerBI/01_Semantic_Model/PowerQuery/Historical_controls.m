let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_historical_controls.csv"), [Delimiter=",", Columns=5, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Stage", type text}, {"Folder", type text}, {"Run", type text}, {"Controls", Int64.Type}, {"Failed", Int64.Type}}, "en-US")
in
    Typed
