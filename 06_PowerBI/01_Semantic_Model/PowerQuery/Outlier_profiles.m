let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_outlier_profiles.csv"), [Delimiter=",", Columns=8, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Measure", type text}, {"N", Int64.Type}, {"Lower_Fence", type number}, {"Upper_Fence", type number}, {"IQR_Flags", Int64.Type}, {"Min", type number}, {"Max", type number}}, "en-US")
in
    Typed
